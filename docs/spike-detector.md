# Spike do detector de placa (Fase 1)

Portão de entrada da Fase 1: nenhum peso de detector brasileiro com
licença redistribuível foi encontrado na auditoria
([auditoria-licencas.md](auditoria-licencas.md)). Este documento registra
o plano do spike e o que já existe. **Nada aqui é modelo pronto.**

## O que já existe

- `packages/plate-core` implementado e testado: formatos antigo/Mercosul,
  correção de confusões por posição e votação temporal
  (`confirmed`/`uncertain`). É a camada que decide; detector e OCR só
  propõem leituras.
- `scripts/generate_synthetic_plates.py`: gerador de placas sintéticas
  próprias (antiga e Mercosul, com caixa e rótulo), para pré-treino e
  teste do pipeline sem depender de dataset restrito.

## Caminhos avaliados

| Caminho | Veredito |
|---|---|
| Peso pronto de placa BR (Roboflow Universe etc.) | Rejeitado sem procedência: licença do peso e do dataset raramente declaradas |
| UFPR-ALPR / RodoSol para treinar | Proibido para distribuição (acadêmico não comercial) |
| YOLO/Ultralytics | Fora do núcleo (AGPL-3.0) |
| RF-DETR core (Apache-2.0) treinado por nós | **Caminho escolhido**: dados sintéticos + capturas próprias com consentimento |
| Veículo via COCO + heurística de placa | Ponte temporária para o Studio; não resolve leitura no Android |

## Plano do spike

1. Gerar lote sintético grande (variação de fonte, ângulo, luz, sujeira,
   oclusão parcial) com manifesto e seed registrados.
2. Coletar capturas próprias consentidas (veículos do projeto/voluntários)
   para validação — nunca placa de terceiro sem base legal registrada.
3. Treinar RF-DETR Nano/Small para a classe `placa`; exportar ONNX
   quantizado; registrar origem, dataset, hash e métricas em
   `models/REGISTRY.md` antes de qualquer distribuição.
4. OCR do recorte: comparar PaddleOCR/PP-OCR (Apache-2.0) com alternativa
   aberta; ML Kit só como opção não padrão após leitura dos termos.
5. Medir no aparelho real: FPS, latência, taxa de leitura confirmada
   correta e — o número que importa — **taxa de confirmação errada**
   após a votação. Meta do spike: zero confirmação errada no conjunto de
   validação, mesmo que isso custe mais leituras `uncertain`.

## Critério de saída do spike

Detector + OCR + votação rodando no Android de teste, com benchmark
publicado (método, conjunto, limitações) e peso registrado. Se o sintético
não generalizar para captura real, o relatório diz isso e o plano muda —
não se declara a Fase 1 concluída com número de laboratório.
