"""Motor de cena puro e testável do VisionFlow Studio.

Não importa supervision, RF-DETR, OpenCV nem FastAPI: recebe detecções já
rastreadas (track_id anônimo e temporário) e decide estados, métricas e
eventos. O adaptador de detector vive em ``detectors.py``.

Regras que valem para todos os módulos (docs/modulos-visao.md):
- estado só muda com confirmação temporal (histerese); antes disso é
  ``incerta`` ou mantém o último estado confirmado com ``pending``;
- nenhuma identificação de pessoas;
- velocidade é sempre estimativa com margem declarada, nunca aferição.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime

from .geometry import PerspectiveTransform, point_in_polygon, polygon_area, segment_crossing

Point = tuple[float, float]
SPEED_DISCLAIMER = "Velocidade estimada por câmera comum — não é radar aferido e não serve para autuação."


@dataclass(frozen=True)
class Detection:
    track_id: int
    class_name: str
    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float = 1.0

    @property
    def anchor(self) -> Point:
        """Base central da caixa: onde o objeto toca o chão/plano da cena."""
        x1, _y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2.0, y2)

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = self.bbox
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)

    @classmethod
    def from_dict(cls, data: dict) -> "Detection":
        bbox = tuple(float(v) for v in data["bbox"])
        if len(bbox) != 4:
            raise ValueError("bbox deve ter [x1, y1, x2, y2]")
        return cls(int(data["track_id"]), str(data["class_name"]), bbox,  # type: ignore[arg-type]
                   float(data.get("confidence", 1.0)))


@dataclass(frozen=True)
class Event:
    type: str
    timestamp: float
    scene_id: str
    zone_id: str | None = None
    line_id: str | None = None
    track_id: int | None = None
    class_name: str | None = None
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"type": self.type, "timestamp": self.timestamp, "scene_id": self.scene_id,
                "zone_id": self.zone_id, "line_id": self.line_id,
                "track_id": self.track_id, "class_name": self.class_name,
                "details": self.details}


# ---------------------------------------------------------------- ocupação
class OccupancyMachine:
    """livre/ocupada/incerta/recém-liberada com histerese temporal.

    ``observed`` é o fato bruto do quadro; o estado confirmado só muda após
    ``confirm_frames`` observações consistentes. ``recém-liberada`` é apenas
    o timer desde a saída (mesa para limpar) — a câmera não inspeciona
    limpeza, e o estado expira sozinho para ``livre``.
    """

    def __init__(self, confirm_frames: int = 3, release_frames: int = 3,
                 recently_vacated_seconds: float = 0.0) -> None:
        self.confirm_frames = max(1, confirm_frames)
        self.release_frames = max(1, release_frames)
        self.recently_vacated_seconds = recently_vacated_seconds
        self.state = "incerta"
        self.pending: str | None = None
        self._streak_occupied = 0
        self._streak_free = 0
        self.state_since: float | None = None
        self.turnover = 0
        self.occupied_seconds = 0.0
        self._occupied_since: float | None = None

    def update(self, observed_occupied: bool, now: float) -> str | None:
        """Devolve o novo estado se houve transição confirmada, senão None."""
        if self.state == "recém-liberada" and self.state_since is not None and \
                now - self.state_since >= self.recently_vacated_seconds:
            return self._set("livre", now)
        if observed_occupied:
            self._streak_occupied += 1
            self._streak_free = 0
        else:
            self._streak_free += 1
            self._streak_occupied = 0

        if observed_occupied and self.state != "ocupada" and \
                self._streak_occupied >= self.confirm_frames:
            self._occupied_since = now
            return self._set("ocupada", now)
        if not observed_occupied and self.state == "ocupada" and \
                self._streak_free >= self.release_frames:
            if self._occupied_since is not None:
                self.occupied_seconds += now - self._occupied_since
                self._occupied_since = None
            self.turnover += 1
            target = "recém-liberada" if self.recently_vacated_seconds > 0 else "livre"
            return self._set(target, now)
        if not observed_occupied and self.state == "incerta" and \
                self._streak_free >= self.release_frames:
            return self._set("livre", now)
        if observed_occupied and self.state != "ocupada":
            self.pending = "ocupada"
        elif not observed_occupied and self.state == "ocupada":
            self.pending = "livre"
        else:
            self.pending = None
        return None

    def _set(self, state: str, now: float) -> str:
        self.state = state
        self.state_since = now
        self.pending = None
        return state

    def snapshot(self, now: float) -> dict:
        occupied = self.occupied_seconds
        if self._occupied_since is not None:
            occupied += now - self._occupied_since
        return {"state": self.state, "pending": self.pending,
                "state_since": self.state_since, "turnover": self.turnover,
                "occupied_seconds": round(occupied, 3)}


# ------------------------------------------------------------------- zonas
@dataclass
class ZoneConfig:
    id: str
    name: str
    kind: str  # parking | table | queue | restricted | area
    polygon: list[Point]
    classes: list[str] = field(default_factory=list)  # vazio = todas
    confirm_frames: int = 3
    release_frames: int = 3
    recently_vacated_seconds: float = 0.0
    max_dwell_seconds: float | None = None      # permanência anormal / vaga excedida
    crowd_threshold: int | None = None          # aglomeração
    allowed_hours: list[tuple[int, int]] = field(default_factory=list)  # [(início, fim)] 0-23
    service_line_id: str | None = None          # fila: linha de atendimento
    queue_alert_size: int | None = None
    queue_alert_wait_seconds: float | None = None

    @classmethod
    def from_dict(cls, d: dict) -> "ZoneConfig":
        return cls(
            id=str(d["id"]), name=str(d.get("name", d["id"])), kind=str(d.get("kind", "area")),
            polygon=[(float(x), float(y)) for x, y in d["polygon"]],
            classes=list(d.get("classes", [])),
            confirm_frames=int(d.get("confirm_frames", 3)),
            release_frames=int(d.get("release_frames", 3)),
            recently_vacated_seconds=float(d.get("recently_vacated_seconds", 0)),
            max_dwell_seconds=d.get("max_dwell_seconds"),
            crowd_threshold=d.get("crowd_threshold"),
            allowed_hours=[(int(a), int(b)) for a, b in d.get("allowed_hours", [])],
            service_line_id=d.get("service_line_id"),
            queue_alert_size=d.get("queue_alert_size"),
            queue_alert_wait_seconds=d.get("queue_alert_wait_seconds"),
        )

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "kind": self.kind,
                "polygon": [list(p) for p in self.polygon], "classes": self.classes,
                "confirm_frames": self.confirm_frames, "release_frames": self.release_frames,
                "recently_vacated_seconds": self.recently_vacated_seconds,
                "max_dwell_seconds": self.max_dwell_seconds,
                "crowd_threshold": self.crowd_threshold,
                "allowed_hours": [list(h) for h in self.allowed_hours],
                "service_line_id": self.service_line_id,
                "queue_alert_size": self.queue_alert_size,
                "queue_alert_wait_seconds": self.queue_alert_wait_seconds}


class PolygonZone:
    """Contagem, entradas/saídas e permanência por track_id numa zona."""

    def __init__(self, config: ZoneConfig) -> None:
        self.config = config
        self.inside: dict[int, float] = {}       # track_id -> instante de entrada
        self.classes_inside: dict[int, str] = {}
        self.in_count = 0
        self.out_count = 0
        self.in_per_class: dict[str, int] = {}
        self.out_per_class: dict[str, int] = {}
        self.current_count = 0
        self.occupancy_ratio = 0.0
        self._loitering_alerted: set[int] = set()
        self._crowd_active = False
        self.occupancy = OccupancyMachine(config.confirm_frames, config.release_frames,
                                          config.recently_vacated_seconds)

    def _accepts(self, det: Detection) -> bool:
        return not self.config.classes or det.class_name in self.config.classes

    def update(self, detections: list[Detection], now: float, scene_id: str,
               hour: int | None) -> list[Event]:
        cfg = self.config
        present = {d.track_id: d for d in detections
                   if self._accepts(d) and point_in_polygon(d.anchor, cfg.polygon)}
        events: list[Event] = []
        for track_id, det in present.items():
            if track_id not in self.inside:
                self.inside[track_id] = now
                self.classes_inside[track_id] = det.class_name
                self.in_count += 1
                self.in_per_class[det.class_name] = self.in_per_class.get(det.class_name, 0) + 1
                events.append(Event("zone_enter", now, scene_id, cfg.id, None,
                                    track_id, det.class_name, {"zone_kind": cfg.kind}))
                if cfg.kind == "restricted" and not self._within_allowed_hours(hour):
                    events.append(Event("intrusion", now, scene_id, cfg.id, None,
                                        track_id, det.class_name,
                                        {"allowed_hours": cfg.allowed_hours, "hour": hour}))
        for track_id in list(self.inside):
            if track_id not in present:
                dwell = now - self.inside.pop(track_id)
                cls = self.classes_inside.pop(track_id, None)
                self._loitering_alerted.discard(track_id)
                self.out_count += 1
                if cls:
                    self.out_per_class[cls] = self.out_per_class.get(cls, 0) + 1
                events.append(Event("zone_exit", now, scene_id, cfg.id, None,
                                    track_id, cls, {"zone_kind": cfg.kind,
                                                    "dwell_seconds": round(dwell, 3)}))
        self.current_count = len(present)
        zone_area = polygon_area(cfg.polygon)
        covered = sum(d.area for d in present.values())
        self.occupancy_ratio = min(1.0, covered / zone_area) if zone_area else 0.0

        if cfg.max_dwell_seconds is not None:
            for track_id, entered in self.inside.items():
                if now - entered > cfg.max_dwell_seconds and track_id not in self._loitering_alerted:
                    self._loitering_alerted.add(track_id)
                    events.append(Event("loitering", now, scene_id, cfg.id, None, track_id,
                                        self.classes_inside.get(track_id),
                                        {"dwell_seconds": round(now - entered, 3),
                                         "threshold_seconds": cfg.max_dwell_seconds}))
        if cfg.crowd_threshold is not None:
            crowded = self.current_count > cfg.crowd_threshold
            if crowded and not self._crowd_active:
                events.append(Event("crowd", now, scene_id, cfg.id, None, None, None,
                                    {"count": self.current_count,
                                     "threshold": cfg.crowd_threshold}))
            self._crowd_active = crowded

        transition = self.occupancy.update(self.current_count > 0, now)
        if transition:
            events.append(Event("occupancy_change", now, scene_id, cfg.id, None, None, None,
                                {"zone_kind": cfg.kind, "state": transition}))
        return events

    def _within_allowed_hours(self, hour: int | None) -> bool:
        if not self.config.allowed_hours:
            return False  # área restrita sem horário permitido: sempre alerta
        if hour is None:
            return True
        return any(start <= hour < end or (start > end and (hour >= start or hour < end))
                   for start, end in self.config.allowed_hours)

    def dwell_seconds(self, track_id: int, now: float) -> float | None:
        entered = self.inside.get(track_id)
        return None if entered is None else now - entered

    def snapshot(self, now: float) -> dict:
        cfg = self.config
        snap = {"id": cfg.id, "name": cfg.name, "kind": cfg.kind,
                "current_count": self.current_count,
                "in_count": self.in_count, "out_count": self.out_count,
                "in_per_class": dict(self.in_per_class),
                "out_per_class": dict(self.out_per_class),
                "occupancy_ratio": round(self.occupancy_ratio, 4),
                "tracks": [{"track_id": t, "class_name": self.classes_inside.get(t),
                            "dwell_seconds": round(now - entered, 3)}
                           for t, entered in sorted(self.inside.items())]}
        if cfg.kind in ("parking", "table"):
            snap["occupancy"] = self.occupancy.snapshot(now)
        return snap


# ------------------------------------------------------------------ linhas
@dataclass
class LineConfig:
    id: str
    name: str
    start: Point
    end: Point
    classes: list[str] = field(default_factory=list)
    confirm_frames: int = 1  # anti-tremulação: observações do novo lado
    perimeter: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "LineConfig":
        return cls(id=str(d["id"]), name=str(d.get("name", d["id"])),
                   start=(float(d["start"][0]), float(d["start"][1])),
                   end=(float(d["end"][0]), float(d["end"][1])),
                   classes=list(d.get("classes", [])),
                   confirm_frames=int(d.get("confirm_frames", 1)),
                   perimeter=bool(d.get("perimeter", False)))

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "start": list(self.start),
                "end": list(self.end), "classes": self.classes,
                "confirm_frames": self.confirm_frames, "perimeter": self.perimeter}


class LineZone:
    """Cruzamentos com sentido; direção +1 = 'in', -1 = 'out'."""

    def __init__(self, config: LineConfig) -> None:
        self.config = config
        self.in_count = 0
        self.out_count = 0
        self.in_per_class: dict[str, int] = {}
        self.out_per_class: dict[str, int] = {}
        self.crossings: list[tuple[float, int, int]] = []  # (ts, direção, track)
        self._prev_anchor: dict[int, Point] = {}
        self._pending: dict[int, tuple[int, int, Point]] = {}  # track -> (direção, streak, âncora pré)

    def update(self, detections: list[Detection], now: float, scene_id: str) -> list[Event]:
        cfg = self.config
        events: list[Event] = []
        seen: set[int] = set()
        for det in detections:
            if cfg.classes and det.class_name not in cfg.classes:
                continue
            seen.add(det.track_id)
            anchor = det.anchor
            prev = self._prev_anchor.get(det.track_id)
            if prev is not None:
                direction = segment_crossing(prev, anchor, cfg.start, cfg.end)
                if direction != 0:
                    if cfg.confirm_frames <= 1:
                        events.append(self._register(direction, det, now, scene_id))
                    else:
                        self._pending[det.track_id] = (direction, 1, prev)
                elif det.track_id in self._pending:
                    pend_dir, streak, pre_anchor = self._pending[det.track_id]
                    # continua do novo lado? confirma após N observações
                    from .geometry import side_of_line
                    if side_of_line(anchor, cfg.start, cfg.end) == pend_dir or \
                            side_of_line(pre_anchor, cfg.start, cfg.end) == -pend_dir and \
                            side_of_line(anchor, cfg.start, cfg.end) == pend_dir:
                        streak += 1
                        if streak >= cfg.confirm_frames:
                            events.append(self._register(pend_dir, det, now, scene_id))
                            del self._pending[det.track_id]
                        else:
                            self._pending[det.track_id] = (pend_dir, streak, pre_anchor)
                    else:
                        del self._pending[det.track_id]  # tremulou de volta
            self._prev_anchor[det.track_id] = anchor
        for track_id in list(self._prev_anchor):
            if track_id not in seen:
                del self._prev_anchor[track_id]
                self._pending.pop(track_id, None)
        return events

    def _register(self, direction: int, det: Detection, now: float, scene_id: str) -> Event:
        if direction > 0:
            self.in_count += 1
            self.in_per_class[det.class_name] = self.in_per_class.get(det.class_name, 0) + 1
        else:
            self.out_count += 1
            self.out_per_class[det.class_name] = self.out_per_class.get(det.class_name, 0) + 1
        self.crossings.append((now, direction, det.track_id))
        event_type = "perimeter_crossing" if self.config.perimeter else "line_crossing"
        return Event(event_type, now, scene_id, None, self.config.id, det.track_id,
                     det.class_name, {"direction": "in" if direction > 0 else "out"})

    def rate_per_minute(self, now: float, window_seconds: float = 300.0,
                        direction: int | None = None) -> float:
        recent = [c for c in self.crossings
                  if now - c[0] <= window_seconds and (direction is None or c[1] == direction)]
        if not recent:
            return 0.0
        span = max(1.0, min(window_seconds, now - recent[0][0] + 1.0))
        return len(recent) / span * 60.0

    def snapshot(self) -> dict:
        return {"id": self.config.id, "name": self.config.name,
                "in_count": self.in_count, "out_count": self.out_count,
                "in_per_class": dict(self.in_per_class),
                "out_per_class": dict(self.out_per_class)}


# -------------------------------------------------------------------- fila
class QueueTracker:
    """Fila sobre uma PolygonZone + linha de atendimento opcional.

    Espera estimada = pessoas na fila / taxa de atendimento medida na linha
    (cruzamentos na janela). Sem taxa medida, a espera é None — estimativa
    sem base não é exibida como número.
    """

    def __init__(self, zone: PolygonZone, service_line: LineZone | None,
                 window_seconds: float = 300.0) -> None:
        self.zone = zone
        self.service_line = service_line
        self.window_seconds = window_seconds
        self.served_tracks: set[int] = set()
        self.abandoned = 0
        self.served = 0
        self._alert_active = False

    def observe_events(self, events: list[Event], now: float, scene_id: str) -> list[Event]:
        extra: list[Event] = []
        # Atendimento primeiro: quem cruza a linha e sai da zona no mesmo
        # quadro foi atendido, não abandonou.
        for event in events:
            if self.service_line and event.line_id == self.service_line.config.id \
                    and event.track_id is not None:
                self.served_tracks.add(event.track_id)
                self.served += 1
        for event in events:
            if event.type == "zone_exit" and event.zone_id == self.zone.config.id \
                    and event.track_id is not None \
                    and event.track_id not in self.served_tracks:
                self.abandoned += 1
                extra.append(Event("queue_abandoned", now, scene_id, self.zone.config.id,
                                   None, event.track_id, event.class_name,
                                   {"dwell_seconds": event.details.get("dwell_seconds")}))
        cfg = self.zone.config
        snap = self.snapshot(now)
        over_size = cfg.queue_alert_size is not None and snap["size"] > cfg.queue_alert_size
        over_wait = cfg.queue_alert_wait_seconds is not None and \
            snap["estimated_wait_seconds"] is not None and \
            snap["estimated_wait_seconds"] > cfg.queue_alert_wait_seconds
        if (over_size or over_wait) and not self._alert_active:
            extra.append(Event("queue_alert", now, scene_id, cfg.id, None, None, None,
                               {"size": snap["size"],
                                "estimated_wait_seconds": snap["estimated_wait_seconds"],
                                "method": snap["wait_method"]}))
        self._alert_active = bool(over_size or over_wait)
        return extra

    def snapshot(self, now: float) -> dict:
        size = self.zone.current_count
        rate = self.service_line.rate_per_minute(now, self.window_seconds) \
            if self.service_line else 0.0
        wait = (size / rate * 60.0) if rate > 0 else None
        dwells = [now - entered for entered in self.zone.inside.values()]
        return {"zone_id": self.zone.config.id, "name": self.zone.config.name,
                "size": size,
                "max_dwell_seconds": round(max(dwells), 3) if dwells else 0.0,
                "mean_dwell_seconds": round(sum(dwells) / len(dwells), 3) if dwells else 0.0,
                "service_rate_per_minute": round(rate, 3),
                "estimated_wait_seconds": round(wait, 1) if wait is not None else None,
                "wait_method": f"tamanho / taxa de atendimento medida em {int(self.window_seconds)}s",
                "served": self.served, "abandoned": self.abandoned}


# --------------------------------------------------------------- velocidade
@dataclass
class Calibration:
    """Escala declarada (m/px) OU homografia de 4 pontos imagem->metros."""
    meters_per_pixel: float | None = None
    source_points: list[Point] | None = None
    target_points_m: list[Point] | None = None
    margin_percent: float = 15.0

    @classmethod
    def from_dict(cls, d: dict | None) -> "Calibration | None":
        if not d:
            return None
        return cls(meters_per_pixel=d.get("meters_per_pixel"),
                   source_points=[(float(x), float(y)) for x, y in d["source_points"]]
                   if d.get("source_points") else None,
                   target_points_m=[(float(x), float(y)) for x, y in d["target_points_m"]]
                   if d.get("target_points_m") else None,
                   margin_percent=float(d.get("margin_percent", 15.0)))

    def to_dict(self) -> dict:
        return {"meters_per_pixel": self.meters_per_pixel,
                "source_points": [list(p) for p in self.source_points] if self.source_points else None,
                "target_points_m": [list(p) for p in self.target_points_m] if self.target_points_m else None,
                "margin_percent": self.margin_percent}


class SpeedEstimator:
    """Velocidade estimada por track sobre janela mínima de tempo."""

    def __init__(self, calibration: Calibration, min_window_seconds: float = 0.5) -> None:
        self.calibration = calibration
        self.min_window = min_window_seconds
        self._transform = PerspectiveTransform(calibration.source_points,
                                               calibration.target_points_m) \
            if calibration.source_points and calibration.target_points_m else None
        if self._transform is None and not calibration.meters_per_pixel:
            raise ValueError("calibração exige meters_per_pixel ou 4 pontos")
        self._history: dict[int, list[tuple[float, Point]]] = {}
        self.latest: dict[int, dict] = {}

    def _to_meters(self, anchor: Point) -> Point:
        if self._transform:
            return self._transform.transform(anchor)
        scale = self.calibration.meters_per_pixel or 0.0
        return (anchor[0] * scale, anchor[1] * scale)

    def update(self, detections: list[Detection], now: float) -> None:
        seen = set()
        for det in detections:
            seen.add(det.track_id)
            pos = self._to_meters(det.anchor)
            hist = self._history.setdefault(det.track_id, [])
            hist.append((now, pos))
            while len(hist) > 2 and now - hist[0][0] > max(self.min_window * 4, 2.0):
                hist.pop(0)
            first_t, first_pos = hist[0]
            dt = now - first_t
            if dt >= self.min_window:
                dist = math.hypot(pos[0] - first_pos[0], pos[1] - first_pos[1])
                kmh = dist / dt * 3.6
                margin = kmh * self.calibration.margin_percent / 100.0
                self.latest[det.track_id] = {
                    "track_id": det.track_id, "class_name": det.class_name,
                    "estimated_kmh": round(kmh, 1),
                    "margin_kmh": round(margin, 1),
                    "range_kmh": [round(max(0.0, kmh - margin), 1), round(kmh + margin, 1)],
                    "window_seconds": round(dt, 3),
                    "disclaimer": SPEED_DISCLAIMER}
        for track_id in list(self._history):
            if track_id not in seen:
                del self._history[track_id]
                self.latest.pop(track_id, None)

    def snapshot(self) -> list[dict]:
        return [self.latest[t] for t in sorted(self.latest)]


# ------------------------------------------------------------------ heatmap
class Heatmap:
    def __init__(self, width: float, height: float, cols: int = 16, rows: int = 12) -> None:
        self.width, self.height, self.cols, self.rows = width, height, cols, rows
        self.grid = [[0] * cols for _ in range(rows)]
        self.total = 0

    def update(self, detections: list[Detection]) -> None:
        for det in detections:
            x, y = det.anchor
            col = min(self.cols - 1, max(0, int(x / self.width * self.cols))) if self.width else 0
            row = min(self.rows - 1, max(0, int(y / self.height * self.rows))) if self.height else 0
            self.grid[row][col] += 1
            self.total += 1

    def snapshot(self) -> dict:
        peak = max((max(row) for row in self.grid), default=0)
        normalized = [[round(v / peak, 3) if peak else 0.0 for v in row] for row in self.grid]
        return {"cols": self.cols, "rows": self.rows, "total": self.total,
                "grid": self.grid, "normalized": normalized}


# -------------------------------------------------------------------- cena
@dataclass
class SceneConfig:
    id: str
    name: str
    width: float = 1280
    height: float = 720
    zones: list[ZoneConfig] = field(default_factory=list)
    lines: list[LineConfig] = field(default_factory=list)
    calibration: Calibration | None = None
    webhook_url: str | None = None
    frozen_frame_threshold: int = 30  # assinaturas idênticas seguidas
    simulated: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "SceneConfig":
        return cls(id=str(d["id"]), name=str(d.get("name", d["id"])),
                   width=float(d.get("width", 1280)), height=float(d.get("height", 720)),
                   zones=[ZoneConfig.from_dict(z) for z in d.get("zones", [])],
                   lines=[LineConfig.from_dict(l) for l in d.get("lines", [])],
                   calibration=Calibration.from_dict(d.get("calibration")),
                   webhook_url=d.get("webhook_url"),
                   frozen_frame_threshold=int(d.get("frozen_frame_threshold", 30)),
                   simulated=bool(d.get("simulated", False)))

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "width": self.width, "height": self.height,
                "zones": [z.to_dict() for z in self.zones],
                "lines": [l.to_dict() for l in self.lines],
                "calibration": self.calibration.to_dict() if self.calibration else None,
                "webhook_url": self.webhook_url,
                "frozen_frame_threshold": self.frozen_frame_threshold,
                "simulated": self.simulated}


class SceneEngine:
    """Uma cena: zonas + linhas + filas + velocidade + heatmap + vigilância."""

    def __init__(self, config: SceneConfig) -> None:
        self.config = config
        self.zones = {z.id: PolygonZone(z) for z in config.zones}
        self.lines = {l.id: LineZone(l) for l in config.lines}
        self.queues = {z.id: QueueTracker(self.zones[z.id],
                                          self.lines.get(z.service_line_id or ""))
                       for z in config.zones if z.kind == "queue"}
        self.speed = SpeedEstimator(config.calibration) if config.calibration else None
        self.heatmap = Heatmap(config.width, config.height)
        self.frames_processed = 0
        self.last_timestamp: float | None = None
        self._last_signature: str | None = None
        self._signature_streak = 0
        self._frozen_alerted = False
        self.alerts: list[dict] = []

    def process_frame(self, timestamp: float, detections: list[Detection],
                      frame_signature: str | None = None,
                      hour: int | None = None) -> tuple[dict, list[Event]]:
        if hour is None and timestamp > 1_000_000_000:  # epoch: hora local do servidor
            hour = datetime.fromtimestamp(timestamp).hour
        events: list[Event] = []
        for zone in self.zones.values():
            events.extend(zone.update(detections, timestamp, self.config.id, hour))
        for line in self.lines.values():
            events.extend(line.update(detections, timestamp, self.config.id))
        for queue in self.queues.values():
            events.extend(queue.observe_events(events, timestamp, self.config.id))
        if self.speed:
            self.speed.update(detections, timestamp)
        self.heatmap.update(detections)

        if frame_signature is not None:
            if frame_signature == self._last_signature:
                self._signature_streak += 1
            else:
                self._signature_streak = 1
                self._frozen_alerted = False
            self._last_signature = frame_signature
            if self._signature_streak >= self.config.frozen_frame_threshold \
                    and not self._frozen_alerted:
                self._frozen_alerted = True
                events.append(Event("camera_frozen", timestamp, self.config.id,
                                    details={"identical_frames": self._signature_streak}))

        self.frames_processed += 1
        self.last_timestamp = timestamp
        alert_types = {"intrusion", "perimeter_crossing", "loitering", "crowd",
                       "queue_alert", "camera_frozen"}
        self.alerts.extend(e.to_dict() for e in events if e.type in alert_types)
        self.alerts = self.alerts[-100:]
        return self.snapshot(timestamp), events

    def snapshot(self, now: float | None = None) -> dict:
        now = self.last_timestamp if now is None else now
        now = now or 0.0
        zones = [z.snapshot(now) for z in self.zones.values()]
        parking = [z for z in zones if z["kind"] == "parking"]
        tables = [z for z in zones if z["kind"] == "table"]
        return {
            "scene_id": self.config.id, "name": self.config.name,
            "simulated": self.config.simulated,
            "label": "SIMULADO" if self.config.simulated else None,
            "frames_processed": self.frames_processed,
            "last_timestamp": self.last_timestamp,
            "zones": zones,
            "lines": [l.snapshot() for l in self.lines.values()],
            "parking": {"total": len(parking),
                        "free": sum(1 for z in parking if z["occupancy"]["state"] == "livre"),
                        "occupied": sum(1 for z in parking if z["occupancy"]["state"] == "ocupada"),
                        "uncertain": sum(1 for z in parking if z["occupancy"]["state"] == "incerta"),
                        "spots": parking},
            "tables": {"total": len(tables),
                       "free": sum(1 for z in tables if z["occupancy"]["state"] == "livre"),
                       "occupied": sum(1 for z in tables if z["occupancy"]["state"] == "ocupada"),
                       "recently_vacated": sum(1 for z in tables
                                               if z["occupancy"]["state"] == "recém-liberada"),
                       "items": tables},
            "queues": [q.snapshot(now) for q in self.queues.values()],
            "speed_estimates": self.speed.snapshot() if self.speed else [],
            "speed_disclaimer": SPEED_DISCLAIMER if self.speed else None,
            "heatmap": self.heatmap.snapshot(),
            "alerts": list(reversed(self.alerts)),
        }
