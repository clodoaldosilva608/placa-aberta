# Plano de benchmark

Sem número medido, sem alegação. Este plano define como as métricas do
PlacaAberta serão produzidas e publicadas.

## Conjuntos de teste

- Apenas dados com licença compatível: capturas próprias com consentimento
  e placas sintéticas geradas pelo projeto, com manifesto (origem, data,
  condições, consentimento) em `datasets/`.
- Datasets acadêmicos não comerciais (UFPR-ALPR, RodoSol) não são usados
  para treino distribuído nem para benchmark público sem autorização formal.
- Separação treino/validação/teste por veículo, nunca por quadro do mesmo
  veículo, para não inflar acerto.

## Métricas

- Acerto exato da placa (7/7 caracteres) por formato: antiga e Mercosul.
- Taxa de leitura incerta (descartada pela votação) e taxa de confirmação
  errada — a segunda é a métrica crítica: alvo próximo de zero.
- FPS de detecção e de OCR e latência ponta a ponta, por aparelho.
- Studio: erro de contagem e erro de velocidade estimada contra trecho e
  tempo medidos manualmente, com margem declarada.

## Publicação

Scripts reproduzíveis, manifesto do conjunto, hardware, versões de modelo
(hash) e limitações acompanham cada resultado em `docs/benchmarks/`.
Resultado negativo também é publicado.
