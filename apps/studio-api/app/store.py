"""Persistência SQLite local: cenas, eventos e métricas por quadro."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path


class Store:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS scenes (
                    id TEXT PRIMARY KEY, config TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id TEXT NOT NULL, timestamp REAL NOT NULL,
                    type TEXT NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id TEXT NOT NULL, timestamp REAL NOT NULL,
                    payload TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_events_scene ON events(scene_id, id);
                CREATE INDEX IF NOT EXISTS idx_metrics_scene ON metrics(scene_id, id);
                """
            )

    # cenas ---------------------------------------------------------------
    def save_scene(self, config: dict) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO scenes(id, config) VALUES(?, ?) "
                "ON CONFLICT(id) DO UPDATE SET config=excluded.config",
                (config["id"], json.dumps(config)))

    def get_scene(self, scene_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT config FROM scenes WHERE id=?",
                                     (scene_id,)).fetchone()
        return json.loads(row["config"]) if row else None

    def list_scenes(self) -> list[dict]:
        with self._lock:
            rows = self._conn.execute("SELECT config FROM scenes ORDER BY id").fetchall()
        return [json.loads(r["config"]) for r in rows]

    def delete_scene(self, scene_id: str) -> bool:
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM scenes WHERE id=?", (scene_id,))
            self._conn.execute("DELETE FROM events WHERE scene_id=?", (scene_id,))
            self._conn.execute("DELETE FROM metrics WHERE scene_id=?", (scene_id,))
        return cur.rowcount > 0

    # eventos e métricas ----------------------------------------------------
    def add_events(self, events: list[dict]) -> None:
        if not events:
            return
        with self._lock, self._conn:
            self._conn.executemany(
                "INSERT INTO events(scene_id, timestamp, type, payload) VALUES(?,?,?,?)",
                [(e["scene_id"], e["timestamp"], e["type"], json.dumps(e)) for e in events])

    def list_events(self, scene_id: str, limit: int = 200,
                    event_type: str | None = None) -> list[dict]:
        query = "SELECT payload FROM events WHERE scene_id=?"
        params: list = [scene_id]
        if event_type:
            query += " AND type=?"
            params.append(event_type)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(limit, 5000)))
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [json.loads(r["payload"]) for r in reversed(rows)]

    def add_metric(self, scene_id: str, timestamp: float, payload: dict) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO metrics(scene_id, timestamp, payload) VALUES(?,?,?)",
                (scene_id, timestamp, json.dumps(payload)))

    def list_metrics(self, scene_id: str, limit: int = 200) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT timestamp, payload FROM metrics WHERE scene_id=? "
                "ORDER BY id DESC LIMIT ?", (scene_id, max(1, min(limit, 5000)))).fetchall()
        return [{"timestamp": r["timestamp"], **json.loads(r["payload"])}
                for r in reversed(rows)]
