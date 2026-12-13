import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine import (Calibration, Detection, Heatmap, LineConfig, LineZone,
                        OccupancyMachine, PolygonZone, QueueTracker, SceneConfig,
                        SceneEngine, SpeedEstimator, ZoneConfig)
from app.geometry import PerspectiveTransform, point_in_polygon, segment_crossing


def det(track, cls, cx, bottom, w=40, h=100):
    return Detection(track, cls, (cx - w / 2, bottom - h, cx + w / 2, bottom), 0.9)


SQUARE = [(0, 0), (100, 0), (100, 100), (0, 100)]


class GeometryTest(unittest.TestCase):
    def test_point_in_polygon(self):
        self.assertTrue(point_in_polygon((50, 50), SQUARE))
        self.assertTrue(point_in_polygon((0, 50), SQUARE))  # borda = dentro
        self.assertFalse(point_in_polygon((150, 50), SQUARE))
        self.assertFalse(point_in_polygon((50, -1), SQUARE))

    def test_segment_crossing_direction_and_bounds(self):
        a, b = (50, 0), (50, 100)
        self.assertEqual(segment_crossing((10, 50), (90, 50), a, b), -1)
        self.assertEqual(segment_crossing((90, 50), (10, 50), a, b), 1)
        self.assertEqual(segment_crossing((10, 50), (20, 50), a, b), 0)
        self.assertEqual(segment_crossing((10, 150), (90, 150), a, b), 0)  # fora do segmento

    def test_perspective_transform_identity_and_scale(self):
        src = [(0, 0), (100, 0), (100, 100), (0, 100)]
        tgt = [(0, 0), (10, 0), (10, 10), (0, 10)]
        t = PerspectiveTransform(src, tgt)
        self.assertAlmostEqual(t.transform((50, 50))[0], 5.0)
        self.assertAlmostEqual(t.transform((100, 100))[1], 10.0)


class OccupancyTest(unittest.TestCase):
    def test_hysteresis_and_recently_vacated(self):
        m = OccupancyMachine(confirm_frames=3, release_frames=2,
                             recently_vacated_seconds=60)
        self.assertEqual(m.state, "incerta")
        self.assertIsNone(m.update(True, 0))
        self.assertIsNone(m.update(True, 1))
        self.assertEqual(m.pending, "ocupada")
        self.assertEqual(m.update(True, 2), "ocupada")
        self.assertIsNone(m.update(False, 3))       # 1 quadro livre não libera
        self.assertEqual(m.state, "ocupada")
        self.assertEqual(m.update(False, 4), "recém-liberada")
        self.assertEqual(m.turnover, 1)
        self.assertIsNone(m.update(False, 30))
        self.assertEqual(m.update(False, 100), "livre")  # timer expira

    def test_starts_free_after_release_frames(self):
        m = OccupancyMachine(confirm_frames=3, release_frames=2)
        m.update(False, 0)
        self.assertEqual(m.update(False, 1), "livre")


class ZoneTest(unittest.TestCase):
    def make_zone(self, **kw):
        return PolygonZone(ZoneConfig(id="z", name="Z", kind="area",
                                      polygon=SQUARE, **kw))

    def test_enter_exit_dwell_and_classes(self):
        zone = self.make_zone(classes=["person"])
        events = zone.update([det(1, "person", 50, 90), det(2, "car", 50, 90)], 0, "s", None)
        self.assertEqual([e.type for e in events], ["zone_enter"])
        self.assertEqual(zone.current_count, 1)
        events = zone.update([], 10, "s", None)
        self.assertEqual(events[0].type, "zone_exit")
        self.assertEqual(events[0].details["dwell_seconds"], 10)
        self.assertEqual((zone.in_count, zone.out_count), (1, 1))
        self.assertEqual(zone.in_per_class, {"person": 1})

    def test_loitering_and_crowd_alert_once(self):
        zone = self.make_zone(max_dwell_seconds=5, crowd_threshold=1)
        people = [det(1, "person", 40, 90), det(2, "person", 60, 90)]
        types = [e.type for e in zone.update(people, 0, "s", None)]
        self.assertIn("crowd", types)
        types = [e.type for e in zone.update(people, 10, "s", None)]
        self.assertEqual(types.count("loitering"), 2)
        self.assertNotIn("crowd", types)  # borda, não repete
        types = [e.type for e in zone.update(people, 20, "s", None)]
        self.assertNotIn("loitering", types)

    def test_restricted_hours(self):
        zone = PolygonZone(ZoneConfig(id="r", name="R", kind="restricted",
                                      polygon=SQUARE, allowed_hours=[(8, 18)]))
        types = [e.type for e in zone.update([det(1, "person", 50, 90)], 0, "s", hour=10)]
        self.assertNotIn("intrusion", types)
        zone.update([], 1, "s", hour=10)
        types = [e.type for e in zone.update([det(1, "person", 50, 90)], 2, "s", hour=22)]
        self.assertIn("intrusion", types)


class LineTest(unittest.TestCase):
    def test_crossing_counts_by_class(self):
        line = LineZone(LineConfig(id="l", name="L", start=(50, 0), end=(50, 100)))
        line.update([det(1, "person", 10, 90)], 0, "s")
        events = line.update([det(1, "person", 90, 90)], 1, "s")
        self.assertEqual(events[0].details["direction"], "out")
        line.update([det(1, "person", 10, 90)], 2, "s")
        self.assertEqual((line.in_count, line.out_count), (1, 1))
        self.assertEqual(line.in_per_class, {"person": 1})

    def test_confirm_frames_anti_flicker(self):
        line = LineZone(LineConfig(id="l", name="L", start=(50, 0), end=(50, 100),
                                   confirm_frames=2))
        line.update([det(1, "person", 10, 90)], 0, "s")
        self.assertEqual(line.update([det(1, "person", 90, 90)], 1, "s"), [])
        events = line.update([det(1, "person", 95, 90)], 2, "s")
        self.assertEqual(len(events), 1)
        self.assertEqual(line.out_count, 1)


class QueueTest(unittest.TestCase):
    def test_wait_estimate_and_abandonment(self):
        zone = PolygonZone(ZoneConfig(id="q", name="Fila", kind="queue",
                                      polygon=[(0, 0), (200, 0), (200, 200), (0, 200)],
                                      service_line_id="svc", queue_alert_size=1))
        line = LineZone(LineConfig(id="svc", name="Caixa", start=(200, 0), end=(200, 200)))
        queue = QueueTracker(zone, line)
        events = []
        # 3 pessoas na fila; pessoa 1 cruza o atendimento em t=10
        for t in range(0, 11):
            people = [det(1, "person", 50 + t * 20, 150),
                      det(2, "person", 80, 150), det(3, "person", 120, 150)]
            ev = zone.update(people, t, "s", None) + line.update(people, t, "s")
            ev += queue.observe_events(ev, t, "s")
            events.extend(ev)
        snap = queue.snapshot(10)
        self.assertEqual(snap["served"], 1)
        self.assertIsNotNone(snap["estimated_wait_seconds"])
        self.assertIn("queue_alert", [e.type for e in events])
        # pessoa 2 sai sem atendimento = abandono
        people = [det(3, "person", 120, 150)]
        ev = zone.update(people, 11, "s", None)
        ev += queue.observe_events(ev, 11, "s")
        self.assertIn("queue_abandoned", [e.type for e in ev])
        self.assertEqual(queue.abandoned, 1)  # só a pessoa 2; a 1 foi atendida


class SpeedHeatmapTest(unittest.TestCase):
    def test_speed_scale_with_margin(self):
        est = SpeedEstimator(Calibration(meters_per_pixel=0.1, margin_percent=10))
        est.update([det(1, "car", 0, 100)], 0.0)
        est.update([det(1, "car", 100, 100)], 1.0)  # 10 m em 1 s = 36 km/h
        snap = est.snapshot()[0]
        self.assertAlmostEqual(snap["estimated_kmh"], 36.0)
        self.assertEqual(snap["range_kmh"], [32.4, 39.6])
        self.assertIn("não é radar", snap["disclaimer"])

    def test_speed_homography(self):
        cal = Calibration(source_points=[(0, 0), (100, 0), (100, 100), (0, 100)],
                          target_points_m=[(0, 0), (10, 0), (10, 10), (0, 10)])
        est = SpeedEstimator(cal)
        est.update([det(1, "car", 0, 50)], 0.0)
        est.update([det(1, "car", 50, 50)], 1.0)  # 5 m em 1 s
        self.assertAlmostEqual(est.snapshot()[0]["estimated_kmh"], 18.0)

    def test_heatmap(self):
        heat = Heatmap(100, 100, cols=2, rows=2)
        heat.update([det(1, "person", 10, 10), det(2, "person", 90, 90)])
        snap = heat.snapshot()
        self.assertEqual(snap["total"], 2)
        self.assertEqual(snap["grid"][0][0], 1)
        self.assertEqual(snap["normalized"][1][1], 1.0)


class SceneEngineTest(unittest.TestCase):
    def test_frozen_frame_and_snapshot_modules(self):
        config = SceneConfig.from_dict({
            "id": "s", "name": "S", "width": 200, "height": 200,
            "frozen_frame_threshold": 3,
            "zones": [{"id": "v1", "name": "Vaga 1", "kind": "parking",
                       "classes": ["car"], "polygon": SQUARE,
                       "confirm_frames": 2, "release_frames": 2}],
            "lines": []})
        engine = SceneEngine(config)
        car = [det(9, "car", 50, 90)]
        engine.process_frame(0, car, frame_signature="abc")
        state, _ = engine.process_frame(1, car, frame_signature="abc")
        self.assertEqual(state["parking"]["occupied"], 1)
        _state, events = engine.process_frame(2, car, frame_signature="abc")
        self.assertIn("camera_frozen", [e.type for e in events])
        _state, events = engine.process_frame(3, car, frame_signature="abc")
        self.assertNotIn("camera_frozen", [e.type for e in events])  # alerta uma vez
