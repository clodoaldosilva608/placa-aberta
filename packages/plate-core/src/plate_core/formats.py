"""Formatos de placa brasileira e correção de confusões de OCR.

Formatos aceitos (7 caracteres):
- antigo:   LLLNNNN  (ex.: ABC1234)
- Mercosul: LLLNLNN  (ex.: ABC1D23)

A correção só troca um caractere quando a posição exige o outro tipo
(letra onde veio dígito, ou dígito onde veio letra) e existe um par de
confusão visual conhecido. Nunca inventa caractere fora dessa tabela:
leitura que não encaixa em nenhum formato é rejeitada, não "adivinhada".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class PlateFormat(Enum):
    OLD = "old"          # LLLNNNN
    MERCOSUL = "mercosul"  # LLLNLNN


_PATTERNS = {
    PlateFormat.OLD: "LLLNNNN",
    PlateFormat.MERCOSUL: "LLLNLNN",
}

# Dígito lido onde o formato exige letra.
_DIGIT_TO_LETTER = {
    "0": "O", "1": "I", "2": "Z", "4": "A",
    "5": "S", "6": "G", "7": "T", "8": "B",
}
# Letra lida onde o formato exige dígito.
_LETTER_TO_DIGIT = {
    "O": "0", "Q": "0", "D": "0", "I": "1", "Z": "2",
    "A": "4", "S": "5", "G": "6", "T": "7", "B": "8",
}

_NON_ALNUM = re.compile(r"[^A-Z0-9]")


def normalize(raw: str) -> str:
    """Maiúsculas, sem separadores: 'abc-1d23' -> 'ABC1D23'."""
    return _NON_ALNUM.sub("", raw.upper())


def classify(plate: str) -> PlateFormat | None:
    """Formato de uma placa já normalizada, ou None se inválida."""
    if len(plate) != 7:
        return None
    for fmt, pattern in _PATTERNS.items():
        if all(
            (ch.isalpha() if kind == "L" else ch.isdigit())
            for ch, kind in zip(plate, pattern)
        ):
            return fmt
    return None


def is_valid(plate: str) -> bool:
    return classify(normalize(plate)) is not None


@dataclass(frozen=True)
class PlateCandidate:
    plate: str
    format: PlateFormat
    corrections: int
    confidence: float


def _fit(text: str, fmt: PlateFormat) -> tuple[str, int] | None:
    """Encaixa `text` no formato corrigindo confusões; None se impossível."""
    out: list[str] = []
    corrections = 0
    for ch, kind in zip(text, _PATTERNS[fmt]):
        if kind == "L" and ch.isalpha():
            out.append(ch)
        elif kind == "N" and ch.isdigit():
            out.append(ch)
        elif kind == "L" and ch in _DIGIT_TO_LETTER:
            out.append(_DIGIT_TO_LETTER[ch])
            corrections += 1
        elif kind == "N" and ch in _LETTER_TO_DIGIT:
            out.append(_LETTER_TO_DIGIT[ch])
            corrections += 1
        else:
            return None
    return "".join(out), corrections


def correct(raw: str, ocr_confidence: float = 1.0) -> PlateCandidate | None:
    """Melhor candidato para uma leitura bruta de OCR, ou None.

    Escolhe o formato com menos correções. A confiança final penaliza cada
    correção (×0.9), para a votação preferir leituras limpas.
    """
    text = normalize(raw)
    if len(text) != 7:
        return None
    best: PlateCandidate | None = None
    for fmt in PlateFormat:
        fitted = _fit(text, fmt)
        if fitted is None:
            continue
        plate, corrections = fitted
        confidence = max(0.0, min(1.0, ocr_confidence)) * (0.9 ** corrections)
        candidate = PlateCandidate(plate, fmt, corrections, confidence)
        if best is None or corrections < best.corrections:
            best = candidate
    return best
