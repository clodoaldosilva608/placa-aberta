# ADR 0003 — Consulta externa somente BYOK com teto de custo

Estado: aceita · Data: 2026-12-13

## Contexto

Não existe API pública oficial unificada de restrições/débitos por placa; provedores comerciais cobram por consulta e exigem contrato.

## Decisão

Consulta é módulo opcional: o usuário contrata o provedor, guarda a própria chave no cofre do aparelho e define teto de consultas. Modo demo é rotulado SIMULADO. Sem scraping governamental e sem chave embutida.

## Consequências

Projeto continua gratuito e legal; em troca, quem quer restrição precisa contratar provedor e arcar com o custo por consulta, exibido antes de gastar.
