"""Tiny SQLite key-value cache.

Caches every Gemini call and every retrieval, so (a) the free-tier quota is not wasted,
(b) interrupted evaluations resume where they stopped, (c) ablations are reproducible.
"""
import hashlib
import json
import os
import sqlite3
import threading


class DiskCache:
    def __init__(self, path=":memory:"):
        if path and path != ":memory:":
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path or ":memory:", check_same_thread=False)
        self._db.execute("CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, val TEXT)")
        self._db.commit()

    @staticmethod
    def key(*parts) -> str:
        h = hashlib.sha256()
        for p in parts:
            h.update(p if isinstance(p, bytes) else str(p).encode("utf-8"))
            h.update(b"\x00")
        return h.hexdigest()

    def get(self, key):
        with self._lock:
            row = self._db.execute("SELECT val FROM kv WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def set(self, key, value):
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO kv (key, val) VALUES (?, ?)",
                (key, json.dumps(value, ensure_ascii=False)),
            )
            self._db.commit()
