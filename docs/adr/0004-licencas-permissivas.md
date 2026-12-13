# ADR 0004 — Somente licenças permissivas no núcleo distribuído

Estado: aceita · Data: 2026-12-13

## Contexto

O projeto é Apache-2.0 e vitrine reutilizável. Componentes AGPL (YOLO/Ultralytics), pesos sob licença de plataforma (RF-DETR Plus/PML) e datasets acadêmicos não comerciais (UFPR-ALPR, RodoSol) contaminariam a redistribuição.

## Decisão

Núcleo usa apenas MIT/Apache-2.0 auditados. Componente incompatível, se suportado, é adaptador opcional fora do binário padrão e documentado. Todo modelo exige registro de procedência e licença de código e pesos.

## Consequências

Redistribuição limpa; em troca, o detector de placa brasileira vira o principal trabalho de engenharia da Fase 1.
