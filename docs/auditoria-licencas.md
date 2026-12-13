# Auditoria de licenças — modelos, datasets e bibliotecas

Data da verificação: 2026-12-13. Esta auditoria orienta o que pode entrar
no núcleo distribuído sob Apache-2.0. Ela não é parecer jurídico; antes de
release comercial, revisar com profissional.

## Bibliotecas e runtimes

| Componente | Uso | Licença | Veredito |
|---|---|---|---|
| roboflow/supervision | rastreamento, zonas, anotação | MIT | ✅ núcleo |
| RF-DETR Nano/Small/Medium/Large | detecção no Studio | Apache-2.0 | ✅ núcleo |
| RF-DETR Atto/Femto/Pico/XL/2XL (`rfdetr[plus]`) | detecção | PML 1.0 | ❌ fora do núcleo |
| PaddleOCR / PP-OCR | OCR | Apache-2.0 | ✅ candidato |
| ONNX Runtime | inferência Android/Studio | MIT | ✅ núcleo |
| ByteTrack | rastreamento | MIT | ✅ núcleo |
| OpenCV | pré-processamento | Apache-2.0 | ✅ núcleo |
| CameraX / Jetpack Compose | Android | Apache-2.0 | ✅ núcleo |
| FastAPI / React | Studio | MIT | ✅ núcleo |
| Ultralytics YOLO (v8/11/26) | detecção | AGPL-3.0 | ❌ fora do núcleo distribuído; no máximo adaptador opcional documentado |
| ML Kit Text Recognition | OCR Android | termos proprietários do Google | ⚠️ só como opção não padrão, após leitura dos termos; preferência é OCR aberto |

## Datasets

| Dataset | Licença/termos | Veredito |
|---|---|---|
| UFPR-ALPR (4.500 imagens, placas brasileiras) | somente pesquisa acadêmica não comercial, mediante acordo | ❌ não redistribuir, não treinar modelo distribuído, não publicar benchmark sem autorização formal |
| RodoSol-ALPR / RodoSol-SR | pesquisa acadêmica não comercial, acordo assinado | ❌ idem |
| CCPD (placas chinesas) | MIT | ⚠️ utilizável, mas domínio diferente do Brasil; não resolve placa Mercosul sozinho |
| Dados próprios com consentimento | do projeto | ✅ caminho principal |
| Placas sintéticas geradas pelo projeto | do projeto | ✅ caminho principal, com validação em dados reais próprios |

## Modelos

Nenhum peso entra no repositório nesta fase. Todo modelo futuro exige
entrada em [`models/REGISTRY.md`](../models/REGISTRY.md) com origem,
dataset de treino, licença do código **e** dos pesos, hash e métricas.
Licença do código não implica licença dos pesos — auditar os dois.

## Fontes consultadas (2026-12-13)

- supervision: repositório e documentação oficiais da Roboflow (MIT).
- RF-DETR: repositório oficial — tamanhos core Apache-2.0; tamanhos Plus
  sob PML 1.0; nota oficial de que YOLOv8/11/26 são AGPL-3.0.
- UFPR-ALPR: página oficial do laboratório da UFPR e repositório do dataset
  — uso acadêmico não comercial.
- PaddleOCR, ONNX Runtime, ByteTrack: repositórios oficiais (Apache-2.0 /
  MIT / MIT).
