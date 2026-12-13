# Arquitetura

## Visão geral

Monorepo com três aplicações e pacotes compartilhados. O Android é a fatia
principal; o Studio é independente e pode rodar sozinho via Docker.

```
placa-aberta/
├── apps/
│   ├── android/        # Kotlin + Compose + CameraX
│   ├── studio-web/     # React + TypeScript
│   └── studio-api/     # Python + FastAPI
├── packages/
│   ├── contracts/      # OpenAPI + JSON Schema
│   └── plate-core/     # regras puras (formato, correção, votação)
├── models/             # registro de modelos (sem pesos no Git)
├── datasets/           # manifestos e scripts (sem dado bruto no Git)
├── docs/
└── scripts/
```

## Android — pipeline de leitura

1. **CameraX `ImageAnalysis`** com estratégia de descartar quadro atrasado
   (backpressure): latência importa mais que processar todos os quadros.
2. **Detecção** de veículo e placa no aparelho (ONNX Runtime), quantizada.
3. **Rastreamento leve** (IoU + filtro alpha-beta) mantém identidade do
   veículo entre quadros para a votação fazer sentido.
4. **OCR do recorte** da placa, com pré-processamento (perspectiva,
   contraste) apenas quando medido como ganho no benchmark.
5. **Validação por posição**: antigo `LLLNNNN`, Mercosul `LLLNLNN`; mapa de
   confusões visuais (O/0, I/1, S/5, B/8, Z/2, G/6) aplicado somente onde o
   formato exige letra ou número.
6. **Votação temporal** (`plate-core`): confirma após N leituras
   consistentes do mesmo veículo acima da confiança mínima; caso contrário,
   a leitura é `incerta` e não gera consulta, alerta nem histórico como fato.
7. **Persistência local** Room/SQLite: leitura, recorte, instante, local
   opcional, confiança, estado da consulta; retenção configurável.
8. **Fila offline** WorkManager com deduplicação por placa+janela, teto de
   custo e confirmação antes de consulta paga.
9. **Listas locais** do usuário com alerta imediato, sem rede.

HUD mostra FPS real de detecção e de OCR medidos no aparelho — nunca
número de marketing.

## Provedores de consulta

Interface única `VehicleLookupProvider`:

- `local` — listas e histórico do aparelho (padrão).
- `demo` — dados fictícios, rotulado `SIMULADO` em toda superfície.
- `byok` — adaptador de API comercial contratada pelo usuário; chave no
  cofre do aparelho; guia passo a passo com link oficial; teste de conexão;
  teto de consultas por sessão/dia; log de custo por consulta.

Contrato de leitura em
[`packages/contracts/plate-reading.schema.json`](../packages/contracts/plate-reading.schema.json).

## Studio — câmera fixa

- FastAPI + `supervision` (MIT) + RF-DETR tamanhos core Apache-2.0 +
  ByteTrack (MIT).
- Entrada: arquivo de vídeo ou stream RTSP da câmera do usuário.
- Calibração: polígono de zona com 4 pontos e medidas reais do trecho;
  transformação de perspectiva para metros.
- Saídas: contagem por linha/zona, permanência, velocidade **estimada**
  com margem, eventos exportáveis; painel React com vídeo anotado.
- Aviso permanente de não aferição: não é radar, não gera multa.
- O Studio é um **motor de cena** reutilizável: os módulos de vagas,
  mesas, filas, fluxo/heatmap e vigilância inteligente compartilham
  detector, rastreador, zonas/linhas e máquina de estados com histerese;
  muda a configuração da cena e as regras. Mapeamento completo, com as
  primitivas do supervision verificadas, em
  [modulos-visao.md](modulos-visao.md).

## Contratos e versionamento

- `packages/contracts` é a fonte da verdade entre Android, Studio e
  provedores; mudança incompatível sobe a versão maior do contrato.
- `plate-core` é puro e testável sem câmera: formato, correção e votação
  têm testes unitários exaustivos antes de qualquer modelo entrar.

## Segurança e privacidade (resumo)

Local-first, sem telemetria, segredos só no cofre do aparelho, retenção
curta e exclusão total. Detalhes em [privacidade-lgpd.md](privacidade-lgpd.md)
e [ameacas.md](ameacas.md).
