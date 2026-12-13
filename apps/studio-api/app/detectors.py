"""Adaptadores de detecção atrás de uma interface única.

- ``DemoDetector``: detecções sintéticas determinísticas, sempre rotuladas
  SIMULADO, para validar o pipeline ponta a ponta sem câmera nem modelo.
- ``SupervisionRFDetrDetector``: adaptador OPCIONAL (supervision MIT +
  RF-DETR core Apache-2.0 + ByteTrack). Import preguiçoso: nada aqui é
  exigido para rodar a API ou os testes. Pesos só entram com registro em
  ``models/REGISTRY.md`` (procedência e licença) — nenhum peso acompanha
  este repositório.

Fontes de vídeo (arquivo/RTSP/webcam) são lidas pelo processo de captura
do usuário, que chama ``detect(frame)`` e envia as detecções ao motor —
ou usa ``POST /scenes/{id}/frames`` de outro processo. A API em si não
abre câmera nem faz upload de vídeo.
"""
from __future__ import annotations

from typing import Any, Protocol

from .engine import Detection, SceneConfig


class Detector(Protocol):
    simulated: bool

    def detect(self, frame: Any, timestamp: float) -> list[Detection]:
        ...


def demo_scene_config() -> SceneConfig:
    """Cena de demonstração SIMULADA: 2 vagas, 2 mesas, fila, área restrita."""
    return SceneConfig.from_dict({
        "id": "demo", "name": "Demonstração SIMULADA", "width": 1280, "height": 720,
        "simulated": True,
        "calibration": {"meters_per_pixel": 0.02, "margin_percent": 20},
        "zones": [
            {"id": "vaga-1", "name": "Vaga 1", "kind": "parking", "classes": ["car"],
             "polygon": [[60, 420], [360, 420], [360, 680], [60, 680]],
             "confirm_frames": 3, "release_frames": 3},
            {"id": "vaga-2", "name": "Vaga 2", "kind": "parking", "classes": ["car"],
             "polygon": [[400, 420], [700, 420], [700, 680], [400, 680]],
             "confirm_frames": 3, "release_frames": 3},
            {"id": "mesa-1", "name": "Mesa 1", "kind": "table", "classes": ["person"],
             "polygon": [[760, 80], [980, 80], [980, 300], [760, 300]],
             "confirm_frames": 3, "release_frames": 3, "recently_vacated_seconds": 120},
            {"id": "mesa-2", "name": "Mesa 2", "kind": "table", "classes": ["person"],
             "polygon": [[1020, 80], [1240, 80], [1240, 300], [1020, 300]],
             "confirm_frames": 3, "release_frames": 3, "recently_vacated_seconds": 120},
            {"id": "fila-caixa", "name": "Fila do caixa", "kind": "queue",
             "classes": ["person"],
             "polygon": [[60, 60], [560, 60], [560, 300], [60, 300]],
             "service_line_id": "atendimento", "queue_alert_size": 4},
            {"id": "estoque", "name": "Estoque (restrito)", "kind": "restricted",
             "classes": ["person"],
             "polygon": [[760, 420], [1240, 420], [1240, 680], [760, 680]],
             "allowed_hours": [[8, 18]]},
        ],
        "lines": [
            {"id": "atendimento", "name": "Atendimento", "start": [560, 60],
             "end": [560, 300], "classes": ["person"]},
            {"id": "entrada", "name": "Entrada", "start": [0, 380], "end": [1280, 380],
             "classes": ["person", "car"]},
        ],
    })


class DemoDetector:
    """Roteiro determinístico por índice de quadro (1 quadro = 1 segundo).

    Carro estaciona na vaga 1, pessoas formam fila e são atendidas, uma
    mesa ocupa e libera, e alguém entra no estoque. Tudo SIMULADO.
    """

    simulated = True

    def __init__(self) -> None:
        self.frame_index = 0

    def detect(self, frame: Any = None, timestamp: float = 0.0) -> list[Detection]:
        i = self.frame_index
        self.frame_index += 1
        dets: list[Detection] = []
        # Carro entra e estaciona na vaga 1 (âncora final ~ (210, 640)).
        car_y = min(640, 300 + i * 40)
        dets.append(Detection(100, "car", (110, car_y - 160, 310, car_y), 0.93))
        # Fila: pessoas 1..5 entram e cruzam a linha de atendimento em sequência.
        for person in range(1, 6):
            start = person
            if i < start:
                continue
            progress = i - start
            x = min(640, 140 + progress * 45)  # cruza x=560 ao ser atendida
            dets.append(Detection(person, "person", (x - 25, 140, x + 25, 280), 0.9))
        # Mesa 1 ocupada dos quadros 4..14, depois recém-liberada.
        if 4 <= i <= 14:
            dets.append(Detection(50, "person", (840, 140, 900, 280), 0.88))
        # Intrusão no estoque a partir do quadro 16.
        if i >= 16:
            dets.append(Detection(60, "person", (950, 500, 1010, 640), 0.91))
        return dets


class SupervisionRFDetrDetector:
    """Adaptador opcional supervision + RF-DETR + ByteTrack (import tardio).

    Requer ``requirements-optional.txt`` e um peso registrado em
    ``models/REGISTRY.md``. Sem isso, levanta erro claro — nunca finge
    detectar.
    """

    simulated = False

    def __init__(self, model_size: str = "small", confidence: float = 0.35) -> None:
        try:
            import supervision as sv  # noqa: F401
            from rfdetr import RFDETRSmall  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "Adaptador opcional indisponível: instale requirements-optional.txt "
                "(supervision + rfdetr) e registre o peso em models/REGISTRY.md."
            ) from exc
        if model_size != "small":
            raise ValueError("nesta fatia só o RF-DETR Small (Apache-2.0) está ligado")
        self._sv = sv
        self._model = RFDETRSmall()
        self._tracker = sv.ByteTrack()
        self.confidence = confidence

    def detect(self, frame: Any, timestamp: float = 0.0) -> list[Detection]:
        detections = self._model.predict(frame, threshold=self.confidence)
        detections = self._tracker.update_with_detections(detections)
        result: list[Detection] = []
        class_names = getattr(detections, "data", {}).get("class_name", [])
        for idx in range(len(detections)):
            x1, y1, x2, y2 = (float(v) for v in detections.xyxy[idx])
            track_id = int(detections.tracker_id[idx]) \
                if detections.tracker_id is not None else idx
            name = str(class_names[idx]) if len(class_names) > idx else str(detections.class_id[idx])
            conf = float(detections.confidence[idx]) if detections.confidence is not None else 1.0
            result.append(Detection(track_id, name, (x1, y1, x2, y2), conf))
        return result
