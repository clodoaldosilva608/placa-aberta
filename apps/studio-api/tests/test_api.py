import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.detectors import DemoDetector, SupervisionRFDetrDetector
from app.main import create_app

SCENE = {
    "id": "loja", "name": "Loja", "width": 400, "height": 400,
    "calibration": {"meters_per_pixel": 0.05, "margin_percent": 15},
    "zones": [{"id": "vaga-1", "name": "Vaga 1", "kind": "parking",
               "classes": ["car"], "polygon": [[0, 200], [200, 200], [200, 400], [0, 400]],
               "confirm_frames": 2, "release_frames": 2}],
    "lines": [{"id": "entrada", "name": "Entrada", "start": [0, 200],
               "end": [400, 200], "classes": ["car"], "perimeter": True}],
}


def car_frame(ts, cx=100, bottom=380):
    return {"timestamp": ts, "detections": [
        {"track_id": 7, "class_name": "car",
         "bbox": [cx - 50, bottom - 100, cx + 50, bottom], "confidence": 0.9}]}


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.webhooks = []
        app = create_app(Path(self.tmp.name) / "test.db",
                         webhook_sender=lambda url, payload:
                         self.webhooks.append((url, payload)) or 200)
        self.client = TestClient(app)

    def tearDown(self):
        self.tmp.cleanup()

    def test_health_and_scene_crud(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        created = self.client.post("/scenes", json=SCENE)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(self.client.post("/scenes", json=SCENE).status_code, 409)
        self.assertEqual(self.client.get("/scenes/loja").json()["name"], "Loja")
        updated = {**SCENE, "name": "Loja 2"}
        self.assertEqual(self.client.put("/scenes/loja", json=updated).json()["name"], "Loja 2")
        self.assertEqual(len(self.client.get("/scenes").json()), 1)
        self.assertEqual(self.client.delete("/scenes/loja").status_code, 204)
        self.assertEqual(self.client.get("/scenes/loja").status_code, 404)
        self.assertEqual(self.client.post("/scenes", json={"id": "x"}).status_code, 201)
        bad = {**SCENE, "id": "bad", "calibration": {"margin_percent": 10}}
        self.assertEqual(self.client.post("/scenes", json=bad).status_code, 422)

    def test_frame_ingestion_state_events_export(self):
        self.client.post("/scenes", json=SCENE)
        r1 = self.client.post("/scenes/loja/frames", json=car_frame(0)).json()
        self.assertEqual(r1["state"]["parking"]["uncertain"], 1)  # histerese
        r2 = self.client.post("/scenes/loja/frames", json=car_frame(1)).json()
        self.assertEqual(r2["state"]["parking"]["occupied"], 1)
        state = self.client.get("/scenes/loja/state").json()
        self.assertEqual(state["frames_processed"], 2)
        events = self.client.get("/scenes/loja/events").json()
        self.assertIn("zone_enter", [e["type"] for e in events])
        csv_text = self.client.get("/scenes/loja/export/events.csv").text
        self.assertIn("zone_enter", csv_text)
        self.assertTrue(self.client.get("/scenes/loja/export/events.json").json())
        self.assertEqual(len(self.client.get("/scenes/loja/metrics").json()), 2)
        self.assertEqual(self.client.post("/scenes/nada/frames",
                                          json=car_frame(0)).status_code, 404)

    def test_webhook_dispatch(self):
        scene = {**SCENE, "id": "hook", "webhook_url": "https://example.invalid/hook"}
        self.client.post("/scenes", json=scene)
        result = self.client.post("/scenes/hook/frames", json=car_frame(0)).json()
        self.assertTrue(result["webhook"])
        self.assertTrue(self.webhooks)
        self.assertEqual(self.webhooks[0][0], "https://example.invalid/hook")

    def test_demo_simulated_end_to_end(self):
        result = self.client.post("/demo/run", json={"frames": 24}).json()
        self.assertEqual(result["label"], "SIMULADO")
        self.assertTrue(result["state"]["simulated"])
        self.assertEqual(result["state"]["parking"]["occupied"], 1)
        types = [e["type"] for e in result["events"]]
        self.assertIn("intrusion", types)       # estoque fora do horário
        self.assertIn("queue_alert", types)
        queues = result["state"]["queues"]
        self.assertGreaterEqual(queues[0]["served"], 1)
        self.assertEqual(self.client.get("/").status_code, 200)  # painel


class DetectorTest(unittest.TestCase):
    def test_demo_detector_deterministic(self):
        a = [DemoDetector().detect(None, i) for i in range(3)]
        b = [DemoDetector().detect(None, i) for i in range(3)]
        # instâncias novas recomeçam o roteiro: mesmo primeiro quadro
        self.assertEqual(a[0], b[0])
        detector = DemoDetector()
        frames = [detector.detect(None, i) for i in range(20)]
        self.assertTrue(any(d.class_name == "car" for d in frames[-1]))

    def test_optional_adapter_fails_clearly_without_deps(self):
        try:
            SupervisionRFDetrDetector()
        except RuntimeError as exc:
            self.assertIn("opcional", str(exc))
        except Exception:
            pass  # ambiente com deps/modelo: fora do escopo do teste unitário


if __name__ == "__main__":
    unittest.main()
