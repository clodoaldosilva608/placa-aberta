#!/usr/bin/env python3
# Valida a Fase 0: arquivos obrigatórios, links internos e schema JSON.
# Sem dependências externas; sai com código 1 listando os problemas.
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

REQUIRED = [
    "README.md", "README.en.md", "LICENSE", "NOTICE", "ROADMAP.md",
    "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md",
    "docs/README.md", "docs/fase-0-relatorio.md", "docs/arquitetura.md",
    "docs/modulos-visao.md",
    "docs/auditoria-licencas.md", "docs/privacidade-lgpd.md",
    "docs/ameacas.md", "docs/backlog.md", "docs/benchmark.md",
    "docs/adr/README.md", "models/REGISTRY.md", "datasets/README.md",
    "packages/contracts/plate-reading.schema.json",
]

LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
problems = []

for rel in REQUIRED:
    if not (ROOT / rel).is_file():
        problems.append(f"arquivo obrigatório ausente: {rel}")

for md in sorted(ROOT.rglob("*.md")):
    text = md.read_text(encoding="utf-8")
    for target in LINK.findall(text):
        target = target.strip().split("#")[0]
        if not target or target.startswith(("http://", "https://", "mailto:")):
            continue
        if not (md.parent / target).resolve().exists():
            problems.append(f"link quebrado em {md.relative_to(ROOT)}: {target}")

schema = ROOT / "packages/contracts/plate-reading.schema.json"
try:
    data = json.loads(schema.read_text(encoding="utf-8"))
    assert data["title"] == "PlateReading"
    assert "confirmed" in json.dumps(data)
except Exception as exc:  # noqa: BLE001
    problems.append(f"schema inválido: {exc}")

license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
if "Apache License" not in license_text or "Version 2.0" not in license_text:
    problems.append("LICENSE não é Apache-2.0")

if problems:
    print("FALHOU:")
    for problem in problems:
        print(" -", problem)
    sys.exit(1)

print(f"OK: {len(REQUIRED)} arquivos obrigatórios, links internos e schema válidos.")
