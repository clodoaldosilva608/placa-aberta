# Como contribuir

Obrigado pelo interesse. Antes de abrir código, leia o
[relatório da Fase 0](docs/fase-0-relatorio.md) e o [backlog](docs/backlog.md).

## Regras da casa

1. **Nada fictício como real.** Dado simulado é rotulado `SIMULADO` em
   código, tela e documentação.
2. **Licença antes do peso.** Nenhum modelo, dataset ou biblioteca entra sem
   procedência e licença registradas (`models/REGISTRY.md`,
   `docs/auditoria-licencas.md`). Pesos e dados brutos não vão para o Git.
3. **Segredo nunca no repositório nem em issue/PR.** Chaves são do usuário,
   guardadas no cofre do aparelho (BYOK).
4. **Privacidade por padrão.** Sem telemetria, sem upload de vídeo, sem
   reconhecimento facial. Placa + hora + local é dado pessoal.
5. **Evidência, não alegação.** PR de funcionalidade traz teste e, quando
   envolve câmera/modelo, evidência reproduzível e limitações.

## Fluxo

- Abra issue descrevendo problema e proposta antes de mudança grande.
- Branch curta a partir de `main`; PR pequeno e revisável; CI verde.
- Commits no imperativo, em português ou inglês.
- Documentação muda junto com o comportamento.

## Desenvolvimento local (Fase 0)

```bash
python3 scripts/check_docs.py
```

As instruções de build do Android e do Studio entram nas Fases 1 e 4.
