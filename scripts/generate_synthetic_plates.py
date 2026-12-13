#!/usr/bin/env python3
"""Gera placas brasileiras sintéticas para o spike do detector (Fase 1).

Motivo: os datasets brasileiros conhecidos (UFPR-ALPR, RodoSol) são
acadêmicos não comerciais e não podem treinar modelo distribuído — ver
docs/auditoria-licencas.md. Este gerador cria dados próprios, com
procedência registrada, para pré-treino e teste do pipeline. Placa
sintética não substitui captura real com consentimento na validação.

Uso:
    python3 scripts/generate_synthetic_plates.py --count 200 --out /tmp/plates

Saída: imagens PNG + labels.jsonl (placa, formato, caixa [x,y,w,h]).
Requer Pillow apenas neste script (não é dependência do aplicativo).
"""

from __future__ import annotations

import argparse
import json
import random
import string
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]


def random_plate(rng: random.Random, mercosul: bool) -> str:
    letters = "".join(rng.choices(string.ascii_uppercase, k=3))
    if mercosul:
        return f"{letters}{rng.randint(0, 9)}{rng.choice(string.ascii_uppercase)}{rng.randint(0, 99):02d}"
    return f"{letters}{rng.randint(0, 9999):04d}"


def render(rng: random.Random, plate: str, mercosul: bool) -> tuple[Image.Image, list[int]]:
    width, height = 640, 480
    bg = tuple(rng.randint(40, 200) for _ in range(3))
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    # ruído de fundo simples (retângulos) para o detector não decorar fundo liso
    for _ in range(rng.randint(5, 20)):
        x, y = rng.randint(0, width), rng.randint(0, height)
        draw.rectangle([x, y, x + rng.randint(10, 120), y + rng.randint(10, 80)],
                       fill=tuple(rng.randint(0, 255) for _ in range(3)))

    plate_w = rng.randint(220, 420)
    plate_h = int(plate_w * 0.32)
    x = rng.randint(0, width - plate_w)
    y = rng.randint(0, height - plate_h)
    face = (245, 245, 245) if mercosul else (200, 200, 200)
    draw.rounded_rectangle([x, y, x + plate_w, y + plate_h], radius=8,
                           fill=face, outline=(20, 20, 20), width=3)
    if mercosul:  # faixa superior azul característica do padrão Mercosul
        draw.rectangle([x + 3, y + 3, x + plate_w - 3, y + int(plate_h * 0.22)],
                       fill=(0, 60, 160))

    font_path = next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    text = plate if mercosul else f"{plate[:3]}-{plate[3:]}"
    font_size = int(plate_h * 0.62)
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    while font_path and bbox[2] - bbox[0] > plate_w - 24 and font_size > 10:
        font_size -= 4
        font = ImageFont.truetype(font_path, font_size)
        bbox = draw.textbbox((0, 0), text, font=font)
    tx = x + (plate_w - (bbox[2] - bbox[0])) // 2
    ty = y + int(plate_h * (0.30 if mercosul else 0.18))
    draw.text((tx, ty), text, fill=(10, 10, 10), font=font)

    angle = rng.uniform(-6, 6)
    img = img.rotate(angle, resample=Image.BILINEAR, fillcolor=bg)
    if rng.random() < 0.4:
        img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.4, 1.4)))
    # caixa aproximada pré-rotação; suficiente para pré-treino, não para benchmark
    return img, [x, y, plate_w, plate_h]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    labels = []
    for i in range(args.count):
        mercosul = rng.random() < 0.7
        plate = random_plate(rng, mercosul)
        img, box = render(rng, plate, mercosul)
        name = f"plate_{i:05d}.png"
        img.save(args.out / name)
        labels.append({"file": name, "plate": plate,
                       "format": "mercosul" if mercosul else "old", "box": box})
    with open(args.out / "labels.jsonl", "w", encoding="utf-8") as fh:
        for row in labels:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{args.count} placas sintéticas em {args.out} (seed {args.seed})")


if __name__ == "__main__":
    main()
