# Contratos compartilhados

Fonte da verdade entre Android, Studio e provedores de consulta.

- [`plate-reading.schema.json`](plate-reading.schema.json) — leitura de
  placa confirmada ou incerta, com confiança, formato e estado da consulta.
- [`scene.schema.json`](scene.schema.json) — configuração de cena do
  Studio (zonas, linhas, módulos), coordenadas normalizadas.
- [`event.schema.json`](event.schema.json) — evento de módulo (ocupação,
  fila, vigilância, placa), sempre com o selo `simulated` explícito.
- OpenAPI do Studio é gerada pela própria API FastAPI em `/docs`.

Mudança incompatível sobe a versão maior do contrato e exige ADR.
