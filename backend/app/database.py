import json
import sqlite3
from pathlib import Path
from typing import Iterable, List, Optional

from .models import Alert, Strategy, StrategyCondition, WatchlistItem


DB_PATH = Path(__file__).resolve().parent.parent / "stock_monitor.db"


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS watchlist (
                symbol TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                joiner TEXT NOT NULL DEFAULT 'AND',
                conditions TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_id INTEGER NOT NULL,
                strategy_name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                name TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                acknowledged INTEGER NOT NULL DEFAULT 0
            );
            """
        )


def list_watchlist() -> List[WatchlistItem]:
    with connect() as conn:
        rows = conn.execute("SELECT symbol, name, added_at FROM watchlist ORDER BY added_at DESC").fetchall()
    return [WatchlistItem(**dict(row)) for row in rows]


def add_watchlist(symbol: str, name: str) -> WatchlistItem:
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO watchlist(symbol, name, added_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (symbol, name),
        )
        row = conn.execute("SELECT symbol, name, added_at FROM watchlist WHERE symbol = ?", (symbol,)).fetchone()
    return WatchlistItem(**dict(row))


def remove_watchlist(symbol: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM watchlist WHERE symbol = ?", (symbol,))


def row_to_strategy(row: sqlite3.Row) -> Strategy:
    payload = dict(row)
    payload["enabled"] = bool(payload["enabled"])
    payload["conditions"] = [StrategyCondition(**item) for item in json.loads(payload["conditions"])]
    return Strategy(**payload)


def list_strategies() -> List[Strategy]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM strategies ORDER BY created_at DESC").fetchall()
    return [row_to_strategy(row) for row in rows]


def get_strategy(strategy_id: int) -> Optional[Strategy]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM strategies WHERE id = ?", (strategy_id,)).fetchone()
    return row_to_strategy(row) if row else None


def create_strategy(name: str, symbol: str, enabled: bool, joiner: str, conditions: Iterable[StrategyCondition]) -> Strategy:
    conditions_json = json.dumps([condition.model_dump() for condition in conditions], ensure_ascii=False)
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO strategies(name, symbol, enabled, joiner, conditions)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, symbol, 1 if enabled else 0, joiner, conditions_json),
        )
        row = conn.execute("SELECT * FROM strategies WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return row_to_strategy(row)


def set_strategy_enabled(strategy_id: int, enabled: bool) -> Optional[Strategy]:
    with connect() as conn:
        conn.execute("UPDATE strategies SET enabled = ? WHERE id = ?", (1 if enabled else 0, strategy_id))
        row = conn.execute("SELECT * FROM strategies WHERE id = ?", (strategy_id,)).fetchone()
    return row_to_strategy(row) if row else None


def delete_strategy(strategy_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM strategies WHERE id = ?", (strategy_id,))


def list_alerts(limit: int = 50) -> List[Alert]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, strategy_id, strategy_name, symbol, name, message, created_at, acknowledged
            FROM alerts
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [Alert(**{**dict(row), "acknowledged": bool(row["acknowledged"])}) for row in rows]


def create_alert(strategy_id: int, strategy_name: str, symbol: str, name: str, message: str) -> Alert:
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO alerts(strategy_id, strategy_name, symbol, name, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (strategy_id, strategy_name, symbol, name, message),
        )
        row = conn.execute(
            "SELECT id, strategy_id, strategy_name, symbol, name, message, created_at, acknowledged FROM alerts WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return Alert(**{**dict(row), "acknowledged": bool(row["acknowledged"])})
