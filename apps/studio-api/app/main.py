"""API FastAPI do VisionFlow Studio.

Local-first: SQLite no disco do usuário, sem conta, sem telemetria, sem
upload de vídeo. A ingestão é de detecções (track_id anônimo), não de
imagens. Webhook HTTP opcional por cena; MQTT ainda não implementado
(declarado, não simulado).
"""
from __future__ import annotations

import csv
import io
import json
import os
import urllib.request
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .detectors import DemoDetector, demo_scene_config
from .engine import Detection, SceneConfig, SceneEngine
from .store import Store


class DetectionIn(BaseModel):
    track_id: int
    class_name: str
    bbox: list[float] = Field(min_length=4, max_length=4)
    confidence: float = 1.0


class FrameIn(BaseModel):
    timestamp: float
    detections: list[DetectionIn] = []
    frame_signature: str | None = None
    hour: int | None = None


class DemoRunIn(BaseModel):
    frames: int = Field(default=24, ge=1, le=600)
    start_timestamp: float = 0.0
    hour: int | None = 22  # fora do horário do estoque: mostra o alerta


def _default_webhook_sender(url: str, payload: dict) -> int:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310 (URL do usuário)
        return response.status


def create_app(db_path: str | Path | None = None,
               webhook_sender: Callable[[str, dict], int] | None = None) -> FastAPI:
    app = FastAPI(title="VisionFlow Studio API", version=__version__)
    store = Store(db_path or os.environ.get("VISIONFLOW_DB", "visionflow-studio.db"))
    engines: dict[str, SceneEngine] = {}
    send_webhook = webhook_sender or _default_webhook_sender
    app.state.store = store
    app.state.engines = engines

    def engine_for(scene_id: str) -> SceneEngine:
        if scene_id not in engines:
            config = store.get_scene(scene_id)
            if config is None:
                raise HTTPException(404, f"cena '{scene_id}' não encontrada")
            engines[scene_id] = SceneEngine(SceneConfig.from_dict(config))
        return engines[scene_id]

    def dispatch_webhook(config: SceneConfig, events: list[dict]) -> list[dict]:
        if not config.webhook_url or not events:
            return []
        results = []
        for event in events:
            try:
                status = send_webhook(config.webhook_url, event)
                results.append({"type": event["type"], "status": status})
            except Exception as exc:  # webhook fora do ar não derruba o pipeline
                results.append({"type": event["type"], "error": str(exc)})
        return results

    def process(scene_id: str, timestamp: float, detections: list[Detection],
                signature: str | None = None, hour: int | None = None) -> dict:
        engine = engine_for(scene_id)
        state, events = engine.process_frame(timestamp, detections, signature, hour)
        event_dicts = [e.to_dict() for e in events]
        store.add_events(event_dicts)
        store.add_metric(scene_id, timestamp, {
            "frames_processed": state["frames_processed"],
            "parking": {k: state["parking"][k] for k in ("total", "free", "occupied", "uncertain")},
            "tables": {k: state["tables"][k] for k in ("total", "free", "occupied", "recently_vacated")},
            "queues": [{"zone_id": q["zone_id"], "size": q["size"],
                        "estimated_wait_seconds": q["estimated_wait_seconds"]}
                       for q in state["queues"]],
            "alerts": len(state["alerts"])})
        webhook = dispatch_webhook(engine.config, event_dicts)
        return {"state": state, "events": event_dicts, "webhook": webhook}

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "service": "visionflow-studio-api",
                "version": __version__, "mqtt": "não implementado"}

    # ------------------------------------------------------------- cenas
    @app.post("/scenes", status_code=201)
    def create_scene(payload: dict) -> dict:
        try:
            config = SceneConfig.from_dict(payload)
            SceneEngine(config)  # valida calibração/zonas na criação
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, f"cena inválida: {exc}") from exc
        if store.get_scene(config.id):
            raise HTTPException(409, f"cena '{config.id}' já existe")
        store.save_scene(config.to_dict())
        engines[config.id] = SceneEngine(config)
        return config.to_dict()

    @app.get("/scenes")
    def list_scenes() -> list[dict]:
        return store.list_scenes()

    @app.get("/scenes/{scene_id}")
    def get_scene(scene_id: str) -> dict:
        config = store.get_scene(scene_id)
        if config is None:
            raise HTTPException(404, f"cena '{scene_id}' não encontrada")
        return config

    @app.put("/scenes/{scene_id}")
    def update_scene(scene_id: str, payload: dict) -> dict:
        if store.get_scene(scene_id) is None:
            raise HTTPException(404, f"cena '{scene_id}' não encontrada")
        payload = {**payload, "id": scene_id}
        try:
            config = SceneConfig.from_dict(payload)
            SceneEngine(config)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(422, f"cena inválida: {exc}") from exc
        store.save_scene(config.to_dict())
        engines[scene_id] = SceneEngine(config)  # estado reinicia com a nova cena
        return config.to_dict()

    @app.delete("/scenes/{scene_id}", status_code=204)
    def delete_scene(scene_id: str) -> Response:
        if not store.delete_scene(scene_id):
            raise HTTPException(404, f"cena '{scene_id}' não encontrada")
        engines.pop(scene_id, None)
        return Response(status_code=204)

    # ---------------------------------------------------------- ingestão
    @app.post("/scenes/{scene_id}/frames")
    def ingest_frame(scene_id: str, frame: FrameIn) -> dict:
        detections = [Detection(d.track_id, d.class_name,
                                tuple(d.bbox), d.confidence)  # type: ignore[arg-type]
                      for d in frame.detections]
        return process(scene_id, frame.timestamp, detections,
                       frame.frame_signature, frame.hour)

    @app.get("/scenes/{scene_id}/state")
    def scene_state(scene_id: str) -> dict:
        return engine_for(scene_id).snapshot()

    @app.get("/scenes/{scene_id}/events")
    def scene_events(scene_id: str, limit: int = 200,
                     type: str | None = None) -> list[dict]:
        engine_for(scene_id)
        return store.list_events(scene_id, limit, type)

    @app.get("/scenes/{scene_id}/metrics")
    def scene_metrics(scene_id: str, limit: int = 200) -> list[dict]:
        engine_for(scene_id)
        return store.list_metrics(scene_id, limit)

    # ---------------------------------------------------------- exportação
    @app.get("/scenes/{scene_id}/export/events.json")
    def export_events_json(scene_id: str) -> JSONResponse:
        engine_for(scene_id)
        return JSONResponse(store.list_events(scene_id, 5000))

    @app.get("/scenes/{scene_id}/export/events.csv")
    def export_events_csv(scene_id: str) -> PlainTextResponse:
        engine_for(scene_id)
        rows = store.list_events(scene_id, 5000)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["timestamp", "type", "scene_id", "zone_id", "line_id",
                         "track_id", "class_name", "details"])
        for e in rows:
            writer.writerow([e["timestamp"], e["type"], e["scene_id"], e["zone_id"],
                             e["line_id"], e["track_id"], e["class_name"],
                             json.dumps(e["details"], ensure_ascii=False)])
        return PlainTextResponse(buffer.getvalue(), media_type="text/csv")

    @app.get("/scenes/{scene_id}/export/metrics.json")
    def export_metrics_json(scene_id: str) -> JSONResponse:
        engine_for(scene_id)
        return JSONResponse(store.list_metrics(scene_id, 5000))

    # --------------------------------------------------------------- demo
    @app.post("/demo/run")
    def run_demo(payload: DemoRunIn) -> dict:
        """Pipeline ponta a ponta com detecções sintéticas — SIMULADO."""
        config = demo_scene_config()
        if store.get_scene(config.id) is None:
            store.save_scene(config.to_dict())
        engines[config.id] = SceneEngine(config)
        detector = DemoDetector()
        result: dict = {}
        for i in range(payload.frames):
            ts = payload.start_timestamp + i
            result = process(config.id, ts, detector.detect(None, ts),
                             signature=f"demo-{i}", hour=payload.hour)
        return {"label": "SIMULADO", "simulated": True,
                "frames": payload.frames, "state": result["state"],
                "events": store.list_events(config.id, 5000)}

    # ------------------------------------------------------------- painel
    web_dir = Path(os.environ.get(
        "VISIONFLOW_WEB_DIR",
        Path(__file__).resolve().parents[2] / "studio-web"))
    if web_dir.is_dir():
        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(web_dir / "index.html")

        app.mount("/static", StaticFiles(directory=web_dir), name="static")

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)

    return app


app = create_app()
