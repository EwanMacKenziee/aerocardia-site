from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

DEFAULT_MAX_AGE_DAYS = 30


class Cache:
    """SQLite response cache keyed by (endpoint, params, fetch date).

    A cached entry is reused until it is older than `max_age_days`, at which
    point the same key is fetched again. This is a deliberately dumb cache —
    one row per call, no invalidation beyond age — because API responses here
    change slowly and correctness (never silently serving stale paid data
    past the window) matters more than storage efficiency.
    """

    def __init__(self, path: str | Path = "cache.sqlite3", max_age_days: int = DEFAULT_MAX_AGE_DAYS):
        self.path = Path(path)
        self.max_age_days = max_age_days
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                endpoint TEXT NOT NULL,
                params TEXT NOT NULL,
                fetched_on TEXT NOT NULL,
                response TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    @staticmethod
    def _key(endpoint: str, params: dict[str, Any]) -> str:
        canonical = json.dumps(params, sort_keys=True, default=str)
        digest = hashlib.sha256(f"{endpoint}:{canonical}".encode()).hexdigest()
        return digest

    def get(self, endpoint: str, params: dict[str, Any], today: date | None = None) -> Any | None:
        today = today or date.today()
        key = self._key(endpoint, params)
        row = self._conn.execute(
            "SELECT fetched_on, response FROM cache WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        fetched_on = date.fromisoformat(row[0])
        if today - fetched_on > timedelta(days=self.max_age_days):
            return None
        return json.loads(row[1])

    def set(self, endpoint: str, params: dict[str, Any], response: Any, today: date | None = None) -> None:
        today = today or date.today()
        key = self._key(endpoint, params)
        self._conn.execute(
            """
            INSERT INTO cache (key, endpoint, params, fetched_on, response)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET fetched_on = excluded.fetched_on,
                                            response = excluded.response
            """,
            (key, endpoint, json.dumps(params, sort_keys=True, default=str), today.isoformat(), json.dumps(response)),
        )
        self._conn.commit()

    def clear(self) -> int:
        cur = self._conn.execute("DELETE FROM cache")
        self._conn.commit()
        return cur.rowcount

    def close(self) -> None:
        self._conn.close()
