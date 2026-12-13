# ADR 0002 — Votação temporal antes de confirmar placa

Estado: aceita · Data: 2026-12-13

## Contexto

OCR de quadro único erra caracteres visualmente próximos e já se observou, em apps de referência, o mesmo veículo gerar leituras divergentes com consulta e alerta sobre placa possivelmente errada.

## Decisão

Placa só é confirmada após N leituras consistentes do mesmo veículo rastreado acima da confiança mínima, com validação de formato por posição. Leitura incerta não consulta, não alerta e não entra no histórico como fato.

## Consequências

Menos falsos positivos e menos gasto com provedor; em troca, confirmação leva alguns quadros a mais e veículos muito rápidos podem ficar incertos — comportamento declarado, não escondido.
