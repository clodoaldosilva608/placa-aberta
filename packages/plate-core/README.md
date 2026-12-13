# plate-core

Regras puras e testáveis, sem câmera, sem modelo e sem dependências
externas. Implementado na Fase 1; o mesmo contrato será portado para o
Android (Kotlin) e reutilizado pelo Studio (Python).

- **Formatos**: validação e normalização do padrão antigo (`LLLNNNN`) e
  Mercosul (`LLLNLNN`).
- **Correção**: confusões visuais de OCR (O/0, I/1, S/5, B/8, Z/2, G/6…)
  corrigidas somente onde o formato exige letra ou número; leitura que
  não encaixa é rejeitada, nunca adivinhada. Cada correção penaliza a
  confiança.
- **Votação temporal** (ADR 0002): placa só é `confirmed` após N leituras
  consistentes do mesmo veículo com confiança média mínima; divergência
  entre leituras mantém `uncertain` — incerta não consulta e não alerta.

## Uso

```python
from plate_core import PlateVoter

voter = PlateVoter(min_votes=3)
result = voter.observe(track_id=7, raw_reading="ABC1D23", ocr_confidence=0.92)
# result.status / result.plate / result.newly_confirmed
```

## Testes

```bash
python3 -m unittest discover -s packages/plate-core/tests -v
```
