# Módulos de visão computacional

Verificação feita em 2026-12-13 no repositório
[`roboflow/supervision`](https://github.com/roboflow/supervision) (MIT) e na
documentação oficial. Conclusão que orienta este projeto:

> **O supervision não é um aplicativo pronto.** Ele é a caixa de ferramentas
> reutilizável — zonas poligonais, linhas de contagem, rastreamento,
> permanência, heatmap, anotadores e utilitários de vídeo/dataset — sobre a
> qual se constroem os módulos. Quem detecta é o modelo (no nosso caso,
> RF-DETR nos tamanhos Apache-2.0); quem decide estado, alerta e métrica é
> a nossa camada de regras. Nenhum módulo abaixo existe "de graça" só por
> instalar a biblioteca.

## Primitivas verificadas no supervision

| Primitiva | O que entrega | Uso nos módulos |
|---|---|---|
| `PolygonZone` | Objetos dentro de um polígono: contagem atual e por classe, entradas/saídas por `tracker_id`, `time_in_zone` (permanência) e `occupancy_ratio` (fração da área coberta) | Vaga, mesa, fila, área restrita, densidade |
| `LineZone` | Cruzamentos de uma linha nos dois sentidos, por classe, com limiar anti-tremulação (`minimum_crossing_threshold`) | Entrada/saída, fluxo, taxa de atendimento |
| ByteTrack (via `sv.ByteTrack`) | Identidade temporária do objeto entre quadros (`tracker_id`) | Permanência, velocidade, não contar duas vezes |
| `ViewTransformer` | Perspectiva imagem → plano real calibrado em metros | Velocidade estimada, posição no mapa da cena |
| Annotators | Caixas, rótulos, zonas, linhas, rastros e heatmap desenhados no quadro | Painel ao vivo e vídeo de evidência |
| `InferenceSlicer` (SAHI) | Inferência fatiada para objetos pequenos/distantes | Vagas e mesas longe da câmera |
| Sinks CSV/JSON | Registro estruturado das detecções | Exportação e auditoria |
| Utilitários de vídeo/dataset | Ler/gravar vídeo, extrair quadros, converter formatos | Calibração e benchmark |

Exemplos oficiais no repositório que servem de referência de implementação
(não de cópia): `count_people_in_zone`, `time_in_zone`, `traffic_analysis`,
`speed_estimation`, `heatmap_and_track` e `tracking`. Todos recomendam
RF-DETR e tratam YOLO/Ultralytics como alternativa — no nosso núcleo,
Ultralytics fica fora pela licença AGPL (ver
[auditoria de licenças](auditoria-licencas.md)).

## Arquitetura comum dos módulos

Todos os módulos do Studio compartilham o mesmo motor; muda a **cena**
(configuração) e as **regras**, não o pipeline:

```text
Fonte (arquivo | RTSP | webcam | Android)
  → Detector (RF-DETR Apache-2.0, adaptador trocável)
  → Rastreador (ByteTrack: tracker_id temporário, sem identificar pessoa)
  → Zonas e linhas da cena (PolygonZone / LineZone)
  → Máquina de estados + regras (histerese temporal, limiares, horários)
  → Eventos e métricas (SQLite local; exportação CSV/JSON; webhook/MQTT opcional)
  → Painel web (quadro anotado, mapa da cena, estados, alertas, histórico)
```

Regras que valem para todos:

- **Estado só muda com confirmação temporal.** Um quadro isolado não vira
  fato: ocupação exige N observações consistentes (histerese), igual à
  votação de placas. Estado intermediário é `incerto`, nunca chute.
- **Sem identificação de pessoas.** `tracker_id` é temporário e anônimo;
  não há reconhecimento facial nem reidentificação entre câmeras.
- **Câmera do usuário, processamento local.** Sem upload de vídeo por
  padrão; retenção curta e configurável; exportação explícita.
- **Métrica com método.** Toda taxa (espera, giro, ocupação) declara como
  foi calculada e suas limitações no painel e na documentação.

## Módulos

### 1. Placas (Android + Studio)

Detecção de veículo/placa, OCR no recorte, correção por formato
(antiga/Mercosul) e votação temporal antes de confirmar. No Studio, a
placa confirmada pode ser associada à vaga ou à entrada/saída da cena.
Consulta externa somente BYOK, como já decidido.

### 2. Tráfego e velocidade estimada

Contagem por linha/zona e por classe (carro, moto, ônibus, caminhão),
fluxo por sentido, permanência e **velocidade estimada** com trecho
calibrado em metros via `ViewTransformer`. Sempre rotulada como estimativa
com margem — nunca radar aferido, nunca autuação.

### 3. Vagas de estacionamento

Uma `PolygonZone` por vaga, desenhada no editor de cena sobre um quadro da
câmera. Estado por vaga: `livre`, `ocupada` ou `incerta`, com histerese;
`time_in_zone` dá o tempo de permanência e o giro por vaga/setor.
Painel mostra mapa de vagas, total livre/ocupado, vagas com permanência
acima do limite e histórico por hora. Placa associada é opcional e só
quando confirmada pela votação. Objetos pequenos/distantes usam
`InferenceSlicer`.

### 4. Mesas e ocupação em restaurante

Uma zona por mesa. Estado: `livre`, `ocupada`, `recém-liberada` (timer
desde a saída, para a equipe limpar) ou `incerta`. Métricas: tempo médio
de ocupação, giro por mesa, mesas ociosas em horário de pico e espera
estimada combinada com o módulo de fila. Limitação declarada: a câmera
não sabe se a mesa está suja — `recém-liberada` é tempo decorrido, não
inspeção de limpeza.

### 5. Filas e atendimento

Zona poligonal da fila contando pessoas (`current_count`), permanência
individual (`time_in_zone`) e linha de atendimento (`LineZone`) medindo a
taxa de saída/atendimento. Espera estimada = pessoas na fila ÷ taxa de
atendimento medida, exibida como estimativa com a janela usada. Alertas
por limiar de tamanho/espera ("abrir outro caixa"), abandono de fila
(entrada sem cruzar a linha de atendimento) e relatório por hora para
escala de equipe.

### 6. Fluxo de pessoas e heatmap

Contagem de entrada/saída por linha, ocupação por área, densidade via
`occupancy_ratio`, permanência por setor e heatmap de circulação para
layout de loja/evento. Sem identificar ninguém: só contagens agregadas.

### 7. Vigilância inteligente (câmera do próprio usuário)

Sobre as mesmas primitivas, regras de evento — não "vigilância" de
terceiros:

- **Intrusão em área restrita:** pessoa/veículo confirmado dentro da zona
  fora do horário permitido.
- **Cruzamento de perímetro:** `LineZone` com sentido (entrou/saiu).
- **Permanência anormal (loitering):** `time_in_zone` acima do limiar.
- **Aglomeração:** contagem/densidade acima do limiar da área.
- **Saúde da câmera:** quadro congelado, perda de sinal e mudança brusca
  de cena (regra nossa, fora do supervision).

Cada evento guarda instante, zona, classe e um recorte de evidência
configurável, com retenção curta. Não há reconhecimento facial, leitura
de placa de terceiros para perseguição nem compartilhamento automático.

## O que o supervision não resolve (nossa responsabilidade)

- Modelo e pesos com licença redistribuível para cada classe/cena
  (pessoa/veículo vêm do RF-DETR/COCO; vaga/mesa podem exigir ajuste fino
  com dados próprios — registro obrigatório em `models/REGISTRY.md`).
- Editor de cena (desenhar zonas/linhas, calibrar metros, nomear vagas e
  mesas) e persistência da configuração versionada.
- Máquinas de estado, histerese, alertas, horários e usuários do painel.
- Desempenho em tempo real no hardware do usuário (FPS real medido e
  exibido, descarte de quadro atrasado, modo só-eventos).
- Privacidade/LGPD de cada implantação: aviso no local, finalidade,
  retenção e acesso — o software fornece os controles, a operação é do
  responsável pela câmera.

## Sequência de entrega

Os módulos entram em fatias verticais sobre o motor comum (ver
[ROADMAP](../ROADMAP.md)): primeiro o Studio base com zonas/linhas e
tráfego; depois ocupação (vagas, mesas, filas) reutilizando a mesma
máquina de estados; vigilância inteligente por último, por exigir as
regras de evento e a revisão de privacidade mais cuidadosa.
