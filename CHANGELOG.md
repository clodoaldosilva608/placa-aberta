# Changelog

Formato baseado em Keep a Changelog; versionamento semântico a partir da
primeira release executável.

## [Não lançado]

### Adicionado
- Primeira versão executável: app Android completo para teste (CameraX,
  OCR, votação, histórico, listas, fila offline, BYOK, APK no CI) e Studio
  com motor de cena, módulos de ocupação/vigilância/tráfego, painel web e
  Docker, com testes unitários e de API no CI.
- Fase 1 iniciada: projeto renomeado para **VisionFlow** (ADR 0006),
  `packages/plate-core` implementado com testes e CI próprios, gerador de
  placas sintéticas e plano do spike do detector.
- Escopo ampliado após verificação do `roboflow/supervision`: módulos de
  vagas, mesas, filas, fluxo/heatmap e vigilância inteligente mapeados em
  `docs/modulos-visao.md`; roadmap reorganizado em 6 fases.
- Fase 0: fundação do projeto — arquitetura, ADRs, auditoria de licenças,
  privacidade/LGPD, modelo de ameaças, contratos iniciais, backlog, plano
  de benchmark, CI de documentação e arquivos de comunidade.
