# Relatório da Fase 0 — Fundação e auditoria

Data: 2026-12-13 · Escopo aprovado pelo mantenedor: **completo**
(Android de placas + Studio de câmera fixa).

## Entregue

- Posicionamento e limites do produto (o que é / o que não é) no README.
- Arquitetura em monorepo com três aplicações e dois pacotes compartilhados.
- Contratos iniciais versionados (`packages/contracts/`), incluindo o
  schema JSON de leitura de placa.
- ADRs 0001–0005: local-first, votação temporal, BYOK, licenças permissivas
  no núcleo e velocidade como estimativa.
- Auditoria de licenças com fontes e data (`auditoria-licencas.md`).
- Privacidade/LGPD e modelo de ameaças antes de qualquer código de câmera.
- Backlog por fase com critérios de aceite e plano de benchmark.
- CI de documentação que valida links internos, arquivos obrigatórios e o
  schema JSON; arquivos de comunidade; proteções do repositório.

## Achados que mudam o plano (honestidade técnica)

1. **O dataset brasileiro mais conhecido não pode alimentar o produto.**
   O UFPR-ALPR é liberado apenas para pesquisa acadêmica não comercial,
   mediante acordo. Ele não entra no repositório, não treina modelo
   distribuído e não vira benchmark público do projeto sem autorização
   formal dos autores. O mesmo cuidado vale para RodoSol-ALPR/SR.
2. **Detector de placa redistribuível é o portão da Fase 1.** Bibliotecas e
   runtimes permissivos existem (supervision MIT, RF-DETR Apache-2.0 nos
   tamanhos core, PaddleOCR Apache-2.0, ONNX Runtime MIT), mas peso de
   detector de placa brasileira com licença clara de redistribuição não foi
   confirmado nesta auditoria. Caminhos: treinar com dados próprios com
   consentimento + placas sintéticas, ou adotar modelo cuja licença seja
   comprovada. YOLO/Ultralytics (AGPL-3.0) fica fora do núcleo distribuído.
3. **Não há consulta de restrições gratuita e oficial por API.** Provedores
   comerciais cobram por consulta; por isso a consulta é módulo opcional
   BYOK com teto de custo, e o valor do projeto está na leitura local.
4. **Nome é de trabalho.** "PlacaAberta" não passou por busca de marca no
   INPI (classes prováveis 9 e 42) nem por análise de similaridade. Antes
   de divulgação ampla, busca registrada e ADR de nome definitivo.

## Pendências e portões

| Item | Tipo | Bloqueia |
|---|---|---|
| Busca de marca no INPI + nome definitivo | decisão do mantenedor | divulgação ampla |
| Detector de placa com licença redistribuível | spike técnico | Fase 1 |
| Dataset próprio/sintético com consentimento e manifesto | coleta planejada | Fase 1 (treino/benchmark) |
| Escolha do provedor BYOK inicial | contrato do usuário | Fase 3 |
| Assinatura de release Android | certificado do mantenedor | Fase 5 |

## Critério de saída da Fase 0

Repositório público com CI verde, proteções ativas, documentação completa e
este relatório. A Fase 1 só começa após aprovação do mantenedor e do spike
do detector.
