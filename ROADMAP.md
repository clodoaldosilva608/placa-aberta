# Roadmap

Cada fase só é declarada concluída com: testes verdes, CI verde, evidência
em aparelho ou ambiente real, documentação atualizada e limitações
declaradas. Funcionalidade simulada nunca é apresentada como real.

## Fase 0 — Fundação e auditoria ✅

- [x] Nome de trabalho e posicionamento (marca definitiva pendente de busca no INPI)
- [x] Arquitetura, contratos iniciais e ADRs 0001–0005
- [x] Auditoria de licenças de modelos, datasets e bibliotecas
- [x] Privacidade/LGPD e modelo de ameaças
- [x] Backlog, critérios de aceite e plano de benchmark
- [x] Repositório público, CI de documentação, proteções e arquivos de comunidade

## Fase 1 — Fatia vertical Android 🚧 em andamento

Câmera → detecção de veículo/placa → OCR → votação temporal → histórico
local. APK de teste gerado no CI e testado em aparelho real.

- [x] `plate-core`: formatos, correção por posição e votação temporal,
      com testes unitários e CI próprios
- [x] Gerador de placas sintéticas e plano do spike do detector
      ([`docs/spike-detector.md`](docs/spike-detector.md))
- [ ] Treinar/validar detector de placa (RF-DETR core, dados próprios)
- [ ] OCR do recorte comparado e medido
- [ ] App Android: CameraX, HUD com FPS real, histórico local, APK no CI

Aceite: leitura confirmada só com votação; HUD com FPS real; histórico
persiste e pode ser apagado; benchmark inicial publicado com método e
limitações; nenhum peso sem registro em `models/REGISTRY.md`.

**Portão de entrada:** resolver o detector de placa com licença
redistribuível (ver auditoria) — treinar com dados próprios/sintéticos ou
adotar modelo auditado. Sem isso, a fase não começa.

## Fase 2 — Listas, alertas, fila offline, exportação

Listas do usuário (permitidos/atenção/frota), alerta local sem internet,
fila offline com deduplicação, exportação CSV/JSON.

## Fase 3 — Provedores BYOK

Interface `VehicleLookupProvider` com implementações `local`, `demo`
(rotulado SIMULADO) e `byok` (chave no cofre do aparelho, guia com link
oficial, teste de conexão, teto de custo por sessão/dia, confirmação antes
de gastar saldo).

## Fase 4 — Studio base (motor de cena + tráfego)

FastAPI + supervision + RF-DETR (tamanhos Apache-2.0), entrada por arquivo
ou RTSP do usuário, editor de cena (zonas poligonais, linhas, calibração
em metros), contagem por classe/sentido, permanência, velocidade estimada
com margem e aviso de não aferição, painel React, Docker Compose.
Mapeamento das primitivas do supervision em
[`docs/modulos-visao.md`](docs/modulos-visao.md).

## Fase 5 — Módulos de ocupação e vigilância inteligente

Sobre o mesmo motor e a mesma máquina de estados com histerese temporal:
vagas de estacionamento (livre/ocupada/incerta, giro e permanência), mesas
de restaurante (livre/ocupada/recém-liberada), filas (tamanho, espera
estimada pela taxa de atendimento, alertas), fluxo de pessoas/heatmap e
vigilância inteligente da câmera do próprio usuário (área restrita,
perímetro, permanência anormal, aglomeração, saúde da câmera). Sem
reconhecimento facial e sem identificar pessoas.

## Fase 6 — Benchmark, release e divulgação

Benchmark público reproduzível, acessibilidade, i18n PT/EN, release
assinada, README com demonstração real e kit de divulgação. iOS é fase
posterior (exige macOS/Xcode).
