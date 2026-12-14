# Validação e simulação de uso real

Data: 2026-12-14 · Executado por Muse a pedido de Barão, antes do teste
em campo da v0.4.1. Método e limitações declarados.

## O que foi testado e o resultado

### 1. Suítes automatizadas
- `plate-core` (Python): 14 testes, OK (inclui o novo teste de múltiplas
  placas no mesmo track).
- Studio API: 21 testes, OK. Smoke real: `/health` 200, demo de 24
  quadros 200, cena criada.
- Documentação: 21 arquivos obrigatórios, links e schema válidos.
- Android: sem JDK no ambiente local; testes JVM e compilação rodam no
  CI a cada PR (verde nas versões publicadas).

### 2. Detector de objetos em imagens reais (Wikimedia)
Mesmo modelo, mesmo pré-processamento e mesmo limiar (45%) do app,
executado localmente com LiteRT:
- Congestionamento: 9 carros + 1 caminhão detectados (59–73%).
- Carros parados em faixa de pedestres: 9 carros + 1 semáforo (54–77%).
- Mesas/cadeiras de restaurante: 8 cadeiras, 1 mesa, 1 banco (52–63%).
- Ciclista na rua: pessoa 83%, bicicleta 82%, carro, semáforos.
- Tempo de inferência em CPU de servidor: 35–78 ms por quadro.

**Bug encontrado e corrigido:** os rótulos estavam deslocados de um
índice (carro aparecia como "bicicleta", cadeira como "bolo") porque a
saída COCO é 0-based e o `labelmap.txt` começa com o fundo. Correção:
`labels[classe + 1]` no `ObjectDetector.kt` (v0.4.2).

### 3. Simulação de uso real no para-brisa (votação)
Sequência de leituras OCR quadro a quadro, incluindo a divergência do
vídeo de referência (mesmo carro lido como duas placas):
`EIR9A07, EIR0A67, EIR9A07, EIR9A07, ABC1D23, ABC1D23, A8C1D23, XYZ9K87×3`

**Bug encontrado e corrigido:** após confirmar a primeira placa, nenhuma
outra confirmava — a votação só olhava a placa líder do track, e no
para-brisa vários veículos passam pelo mesmo track de sessão. Correção
no `plate-core` (Python e Kotlin): cada placa confirma pelos próprios
votos, uma vez. Resultado após a correção: as 3 placas confirmam, a
leitura divergente não vira fato e `A8C1D23` é corrigida para
`ABC1D23` pela regra de posição.

### 4. APK entregue
v0.4.1 íntegro (571 entradas, 82,6 MB), modelo e bibliotecas nativas
presentes e sem compressão onde exigido.

## O que só o aparelho prova (reteste pedido a Barão)
1. Instalar a v0.4.2 por cima, abrir: deve abrir no módulo Trânsito
   sem fechar por pelo menos 1 minuto.
2. Apontar para a rua/carros: caixas com rótulos certos (carro =
   "carro"), contadores mudando.
3. Apontar para 2 placas em sequência: as duas devem confirmar e
   aparecer nos cartões inferiores e no Histórico.
4. Trocar pelos módulos Vagas, Mesas, Filas e Vigilância: contadores
   coerentes com a cena.
Se fechar, informar o momento (abrir o app, abrir a câmera ou após
segundos) e print de qualquer mensagem vermelha.
