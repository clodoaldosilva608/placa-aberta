# ADR 0001 — Local-first, sem conta e sem telemetria

Estado: aceita · Data: 2026-12-13

## Contexto

Leitura de placa com hora e local é dado pessoal; um serviço central criaria base sensível e custo permanente para um projeto aberto.

## Decisão

Todo o núcleo funciona no aparelho ou no Studio do usuário. Sem conta, sem nuvem do projeto, sem telemetria por padrão. Rede só para o provedor BYOK que o usuário ativar.

## Consequências

Privacidade e custo sob controle; em troca, não há sincronização entre aparelhos na v1 e cada usuário é responsável pelo próprio backup/exportação.
