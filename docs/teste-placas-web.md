# Teste de leitura com placas reais da web

Data: 2026-12-13 · Método declarado, sem maquiagem.

## Método

Cinco imagens públicas do Wikimedia Commons (categoria *License plates
of Brazil*) foram lidas por um modelo de visão (Gemini, via chave BYOK do
responsável pelo projeto, pelo espaço seguro) e cada leitura passou pelo
`plate-core` (formato + correção por posição), o mesmo núcleo testado do
aplicativo.

**Limitação do método:** isto valida a cadeia leitura → formato →
correção com placas reais, mas **não** é o OCR do aparelho (ML Kit). A
prova do OCR no celular é o teste em campo: apontar a câmera para placas
reais e conferir a confirmação pela votação. Detector de veículo/placa
continua sendo o spike da Fase 1.

## Resultado

| Imagem (Wikimedia) | Leitura | plate-core | Veredito |
|---|---|---|---|
| Placa Mercosul QIW2D59 | `QIW2D59` | Mercosul, 0 correções | exata |
| Placa antiga HQW-5678 | `HQW5678` | antigo, 0 correções | exata |
| Placa antiga KLV-8465 | `KLV8465` | antigo, 0 correções | exata |
| Placas Mercosul 2020 (6 placas na foto) | `QTP5F71`, `CXZ7B41`, `BOK3C58`, `OYW4R26`, `MSK9B10`, `DKV0I01` | todas Mercosul, 0 correções | exatas |
| Placa "A0B1CD2" (exemplo ilustrativo) | `AOB1CD2` | corrigida para `AOB1C02` (1 correção) | a placa da imagem é um exemplo fora do formato válido (letra onde o Mercosul exige dígito); o núcleo corrigiu pela regra declarada em vez de aceitar como fato |

Resumo: **9 de 9 placas reais válidas lidas exatamente**; a única
divergência foi numa placa ilustrativa inválida, tratada pela correção
por posição com penalidade de confiança — e, no aplicativo, uma leitura
assim ainda precisaria vencer a votação temporal para virar fato.
