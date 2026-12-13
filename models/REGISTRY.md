# Registro de modelos

Nenhum peso é redistribuído neste repositório na Fase 0. Todo modelo futuro
exige uma linha completa aqui **antes** do merge, com licença do código e
dos pesos auditadas separadamente.

| Modelo | Tarefa | Origem | Dataset de treino | Licença (código / pesos) | Hash SHA-256 | Métricas |
|---|---|---|---|---|---|---|
| SSD MobileNet v1 quantizado (COCO) | detecção de objetos no Android (veículos, pessoas, semáforo, pare, mesas/cadeiras) | TensorFlow (storage.googleapis.com/download.tensorflow.org) | COCO | Apache-2.0 / Apache-2.0 | `e4b118e5e4531945de2e659742c7c590f7536f8d0ed26d135abcfe83b4779d13` | modelo oficial pré-treinado; validação em campo pendente |

Candidatos auditados em [`docs/auditoria-licencas.md`](../docs/auditoria-licencas.md):
RF-DETR core (Apache-2.0) para o Studio; PaddleOCR/PP-OCR (Apache-2.0) como
candidato a OCR; detector de placa brasileira ainda sem candidato com
licença redistribuível confirmada — é o spike da Fase 1.
