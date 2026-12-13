# VisionFlow 👁️

**Visão computacional com câmera comum — placas, vagas, mesas, filas,
fluxo e vigilância inteligente. Open-source, local-first e auditável.**

> ⚠️ **Estado atual: primeira versão executável para teste.** App Android
> (câmera, OCR, votação, histórico, listas, fila offline, BYOK) com APK
> debug gerado no CI e Studio (motor de cena + módulos de vagas, mesas,
> filas, fluxo, vigilância e tráfego) com painel web e Docker. Limitações
> declaradas: detector de veículo/placa ainda é spike (OCR lê o quadro
> inteiro), detector real do Studio aguarda peso registrado e câmera do
> usuário, e o design final vem do Google Stitch. Nada simulado é
> apresentado como real — demo é rotulado `SIMULADO`.

O VisionFlow transforma um celular Android e uma câmera comum em
ferramentas de visão computacional para usos legítimos e declarados:
controle de acesso, estacionamento, restaurante, varejo, pátio, frota
própria, estudo e demonstração técnica.

## Dois módulos, um projeto

| Módulo | O que faz | Stack |
|---|---|---|
| **Android** | Lê placas brasileiras em tempo real no aparelho (antiga e Mercosul), com votação entre quadros, histórico local, listas próprias com alerta e fila offline | Kotlin, Jetpack Compose, CameraX, ONNX Runtime |
| **Studio** | Câmera fixa com módulos sobre o mesmo motor: tráfego e velocidade **estimada**, vagas de estacionamento, mesas livres/ocupadas, filas e espera, fluxo/heatmap e vigilância inteligente (área restrita, perímetro, permanência) | Python, FastAPI, supervision, RF-DETR, React |

## Princípios inegociáveis

- **Local-first:** funciona sem conta, sem telemetria e sem upload de vídeo.
- **Sem leitura incerta virando fato:** placa só é confirmada após leituras
  consistentes do mesmo veículo; abaixo disso, não consulta e não alerta.
- **Consulta externa só BYOK:** não existe API pública oficial unificada de
  restrições/débitos por placa. Quem quiser consultar contrata um provedor,
  cola a própria chave no cofre do aparelho e define um teto de custo.
  Sem scraping de Detran, sem captcha contornado, sem chave embutida.
- **Velocidade é estimativa:** câmera comum não é radar aferido e não serve
  para multar ninguém. A interface e a documentação dizem isso sempre.
- **Nada fictício como real:** modo demo é rotulado `SIMULADO` em toda tela;
  métrica só entra no README depois de medida em benchmark reproduzível.
- **Licenças auditadas:** nenhum modelo ou dataset entra sem procedência e
  licença registradas em [`models/REGISTRY.md`](models/REGISTRY.md).

## Arquitetura em uma imagem

```mermaid
flowchart LR
  CAM[Câmera Android] --> DET[Detecção veículo/placa<br/>no aparelho]
  DET --> OCR[OCR do recorte]
  OCR --> VOTE{Votação entre quadros<br/>confiança mínima}
  VOTE -->|confirmada| DB[(Histórico local<br/>SQLite/Room)]
  VOTE -->|incerta| DROP[Descarta como fato]
  DB --> LIST[Listas do usuário<br/>alerta local]
  DB --> QUEUE[Fila offline<br/>WorkManager]
  QUEUE -->|opcional, BYOK| API[Provedor contratado<br/>pelo usuário]
  RTSP[Câmera fixa / vídeo] --> STUDIO[Studio FastAPI<br/>supervision + RF-DETR]
  STUDIO --> WEB[Painel web React]
```

Detalhes em [`docs/arquitetura.md`](docs/arquitetura.md).

## Fases

- [x] **Fase 0 — Fundação e auditoria** (este estado)
- [x] **Fase 1 — Fatia vertical Android:** câmera → OCR → votação → histórico, APK de teste no CI *(detector de placa segue como spike)*
- [x] **Fase 2 — Listas, alertas locais, fila offline e exportação**
- [x] **Fase 3 — Provedores BYOK + demo rotulado + teto de custo**
- [x] **Fase 4 — Studio base:** motor de cena (zonas/linhas), tráfego, velocidade estimada, Docker
- [x] **Fase 5 — Módulos de ocupação:** vagas, mesas, filas, fluxo/heatmap e vigilância inteligente *(validação com câmera real pendente)*
- [ ] **Fase 6 — Benchmark público, acessibilidade, PT/EN, release e divulgação**

Critérios de aceite de cada fase em [`ROADMAP.md`](ROADMAP.md) e backlog em
[`docs/backlog.md`](docs/backlog.md).

## Documentação

- [Índice da documentação](docs/README.md)
- [Relatório da Fase 0](docs/fase-0-relatorio.md)
- [Módulos de visão computacional](docs/modulos-visao.md)
- [Auditoria de licenças de modelos e datasets](docs/auditoria-licencas.md)
- [Privacidade e LGPD](docs/privacidade-lgpd.md)
- [Modelo de ameaças](docs/ameacas.md)
- [Plano de benchmark](docs/benchmark.md)
- [Decisões de arquitetura (ADRs)](docs/adr/README.md)

## O que este projeto não é

Não é clone de nenhum aplicativo existente, não usa marca ou interface de
terceiros, não identifica pessoas ou rostos, não é instrumento de
fiscalização nem de perseguição e não promete base de restrições gratuita.

## Licença

[Apache-2.0](LICENSE). Componentes de terceiros mantêm suas licenças —
ver [`NOTICE`](NOTICE) e a [auditoria de licenças](docs/auditoria-licencas.md).

English summary: [README.en.md](README.en.md)
