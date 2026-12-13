# Studio API

Backend Python + FastAPI do VisionFlow Studio: motor de cena local-first
para câmera fixa — vagas, mesas, filas, fluxo/heatmap, velocidade
**estimada** e vigilância inteligente sobre o mesmo pipeline
(ver [`docs/modulos-visao.md`](../../docs/modulos-visao.md)).

**Estado: motor + API + painel funcional implementados e testados.**
Design fino do painel vem depois (Google Stitch). Detector real
(supervision + RF-DETR) é adaptador opcional com import preguiçoso e peso
registrado em `models/REGISTRY.md`; sem ele, a ingestão de detecções e o
modo demo SIMULADO validam o pipeline ponta a ponta.

## Como rodar

```bash
cd apps/studio-api
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
# painel em http://localhost:8000/  ·  docs da API em /docs
```

Docker (API + painel):

```bash
cd apps/studio-api && docker compose up --build
```

## Testes

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## API (resumo)

| Rota | Uso |
|---|---|
| `GET /health` | saúde do serviço |
| `POST/GET /scenes`, `GET/PUT/DELETE /scenes/{id}` | CRUD de cenas (zonas/linhas/módulos/calibração) |
| `POST /scenes/{id}/frames` | ingestão de detecções rastreadas de um quadro |
| `GET /scenes/{id}/state` | estado ao vivo (vagas, mesas, filas, fluxo, alertas, heatmap) |
| `GET /scenes/{id}/events`, `/metrics` | histórico em SQLite local |
| `GET /scenes/{id}/export/events.csv\|json`, `metrics.json` | exportação |
| `POST /demo/run` | demonstração com detecções sintéticas — **SIMULADO** |

Webhook HTTP opcional por cena (`webhook_url`): cada evento é POSTado em
JSON; falha do webhook não derruba o pipeline. **MQTT: não implementado**
(declarado no `/health`, não simulado).

## Regras do motor

- Estado de ocupação só muda com histerese temporal; antes é `incerta`.
- `recém-liberada` é timer desde a saída da mesa, não inspeção de limpeza.
- Espera de fila = tamanho / taxa de atendimento medida; sem taxa, `null`.
- Velocidade é estimativa com margem e aviso permanente — não é radar
  aferido e não serve para autuação (ADR 0005).
- Sem identificação de pessoas: `track_id` anônimo e temporário.
- Entrada por arquivo/RTSP/webcam é do processo de captura do usuário,
  que usa o adaptador `Detector` ou posta detecções na API; a API não
  abre câmera nem faz upload de vídeo.
