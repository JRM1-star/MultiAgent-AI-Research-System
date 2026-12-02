"""SQLite cache + daily run limit (protects API quota on a public deploy)."""
import json
import os
import sqlite3
import time
from contextlib import closing
from datetime import date
from pathlib import Path

DB_PATH = Path(os.getenv("CACHE_DB", ".cache/research.db"))
TTL = int(os.getenv("CACHE_TTL_HOURS", "24")) * 3600
DAILY_LIMIT = int(os.getenv("DAILY_RUN_LIMIT", "30"))


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS reports (key TEXT PRIMARY KEY, created REAL, payload TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS runs (day TEXT PRIMARY KEY, n INTEGER)")
    return conn


def make_key(topic: str) -> str:
    return " ".join(topic.lower().split())


def get(topic: str):
    with closing(_connect()) as conn:
        row = conn.execute("SELECT created, payload FROM reports WHERE key=?", (make_key(topic),)).fetchone()
    if not row or time.time() - row[0] > TTL:
        return None
    return json.loads(row[1])


def put(topic: str, state: dict) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO reports VALUES (?, ?, ?)",
                     (make_key(topic), time.time(), json.dumps(state, default=str)))


def runs_today() -> int:
    with closing(_connect()) as conn:
        row = conn.execute("SELECT n FROM runs WHERE day=?", (date.today().isoformat(),)).fetchone()
    return row[0] if row else 0


def record_run() -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("INSERT INTO runs VALUES (?, 1) ON CONFLICT(day) DO UPDATE SET n = n + 1",
                     (date.today().isoformat(),))


def within_limit() -> bool:
    return runs_today() < DAILY_LIMIT