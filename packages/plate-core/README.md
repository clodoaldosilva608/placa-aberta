# plate-core

Regras puras e testáveis, sem câmera e sem modelo:

- validação e normalização dos formatos antigo (`LLLNNNN`) e Mercosul
  (`LLLNLNN`);
- correção de confusões visuais por posição (O/0, I/1, S/5, B/8, Z/2, G/6)
  somente onde o formato exige letra ou número;
- votação temporal por veículo rastreado e decisão
  `confirmed`/`uncertain` (ADR 0002).

Implementação e testes unitários entram na Fase 1, antes do pipeline de
câmera. Este diretório é especificação, não código pronto.
