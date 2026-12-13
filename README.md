# VisionFlow 👁️

**Visão computacional com câmera comum — placas, vagas, mesas, filas,
fluxo e vigilância inteligente. Open-source, local-first e auditável.**

> ⚠️ **Estado atual: Fase 1 em andamento.** Ainda não há aplicativo para
> instalar. Já existe código real e testado do núcleo de placas
> (`packages/plate-core`) e o gerador de placas sintéticas do spike do
> detector; o aplicativo Android e o Studio vêm nas fatias seguintes.
> Quando houver APK, esta seção dirá como testar, com evidência.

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
- [ ] **Fase 1 — Fatia vertical Android** *(em andamento: `plate-core` testado e spike do detector iniciados)*: câmera → detecção → OCR → votação → histórico, com APK de teste no CI
- [ ] **Fase 2 — Listas, alertas locais, fila offline e exportação**
- [ ] **Fase 3 — Provedores BYOK + demo rotulado + teto de custo**
- [ ] **Fase 4 — Studio base:** motor de cena (zonas/linhas), tráfego, velocidade estimada, Docker
- [ ] **Fase 5 — Módulos de ocupação:** vagas, mesas, filas, fluxo/heatmap e vigilância inteligente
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
