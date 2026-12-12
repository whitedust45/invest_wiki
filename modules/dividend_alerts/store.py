"""Private SQLite store shared by the local CLI and the two user interfaces."""

from __future__ import annotations

import hashlib
import json
import re
import os
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import replace
from pathlib import Path

from modules.market_data.api import dividend_candidates
from .rules import A_SHARE, Rule


def data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return Path(os.environ.get("INVEST_ALERT_HOME") or base / "InvestWiki" / "alerts")


def candidates() -> list[dict]:
    """Only names and codes cross this boundary. Never use a Wiki valuation as a close."""
    return [item for item in dividend_candidates() if A_SHARE.fullmatch(item["symbol"])]


class Conflict(ValueError):
    def __init__(self, message="这条规则已在其他窗口修改，请刷新后再试"):
        super().__init__(message)


def ulid() -> str:
    alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    value = ((time.time_ns() // 1_000_000) << 80) | secrets.randbits(80)
    return "".join(alphabet[(value >> shift) & 31] for shift in range(125, -1, -5))


def encode(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def claim_edit(conn, action: str, symbol: str, payload: dict, key: str | None) -> bool:
    """Record successful edits in the same transaction as the rule. No credentials or raw keys."""
    if key is not None and (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", key)):
        raise ValueError("请求键格式无效")
    canonical = json.dumps([action, payload], sort_keys=True, ensure_ascii=False, allow_nan=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).digest()
    key_hash = hashlib.sha256(key.encode("ascii")).digest() if key else None
    if key_hash:
        existing = conn.execute("SELECT request_hash FROM rule_edits WHERE key_hash=?", (key_hash,)).fetchone()
        if existing:
            if existing["request_hash"] != digest:
                raise Conflict("请求键已用于不同的操作，请重新核对规则")
            return False
    conn.execute(
        "INSERT INTO rule_edits(edit_id,action,symbol,key_hash,request_hash) VALUES (?,?,?,?,?)",
        (ulid(), action, symbol, key_hash, digest),
    )
    return True


class AlertStore:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "alerts.sqlite3"
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS rules (
                    id INTEGER PRIMARY KEY, rule_id TEXT UNIQUE NOT NULL, symbol TEXT UNIQUE NOT NULL,
                    version TEXT NOT NULL, active_from TEXT NOT NULL, config TEXT NOT NULL, last_result TEXT
                );
                CREATE TABLE IF NOT EXISTS rule_edits (
                    id INTEGER PRIMARY KEY, edit_id TEXT UNIQUE NOT NULL, action TEXT NOT NULL, symbol TEXT NOT NULL,
                    key_hash BLOB UNIQUE, request_hash BLOB NOT NULL, changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY, report_id TEXT UNIQUE NOT NULL, trade_date TEXT UNIQUE NOT NULL,
                    checked_at TEXT NOT NULL, results TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY, run_id TEXT UNIQUE NOT NULL, payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY, notification_id TEXT UNIQUE NOT NULL, report_id TEXT NOT NULL,
                    channel TEXT NOT NULL, status TEXT NOT NULL, lease_until INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(report_id, channel)
                );
            """
            )

    @contextmanager
    def connection(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=10)) as conn, conn:
            conn.row_factory = sqlite3.Row
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn

    def rules(self) -> list[dict]:
        with self.connection() as conn:
            return [
                {
                    **json.loads(row["config"]),
                    "version": row["version"],
                    "activeFrom": row["active_from"],
                    "last": json.loads(row["last_result"] or "null"),
                }
                for row in conn.execute("SELECT * FROM rules ORDER BY id")
            ]

    def latest_day(self) -> str:
        with self.connection() as conn:
            return conn.execute("SELECT COALESCE(MAX(trade_date), '') FROM reports").fetchone()[0]

    def history(self, limit=30, before="") -> list[dict]:
        with self.connection() as conn:
            return [
                {
                    "date": row["trade_date"],
                    "checkedAt": row["checked_at"],
                    "results": json.loads(row["results"]),
                    "delivery": dict(
                        conn.execute(
                            "SELECT channel,status FROM notifications WHERE report_id=?", (row["report_id"],)
                        )
                    ),
                }
                for row in conn.execute(
                    "SELECT * FROM reports WHERE trade_date < ? ORDER BY trade_date DESC LIMIT ?",
                    (before or "9999-12-31", limit),
                )
            ]

    def save(self, data: dict, today: str, *, key: str | None = None) -> None:
        rule = Rule.parse(data)
        version = data.get("version")
        if version is not None and not isinstance(version, str):
            raise ValueError("规则版本无效")
        with self.connection(write=True) as conn:
            if not claim_edit(conn, "save", rule.symbol, {**rule.public(), "version": version}, key):
                return
            old = conn.execute("SELECT * FROM rules WHERE symbol=?", (rule.symbol,)).fetchone()
            if version != (old["version"] if old else None):
                raise Conflict()
            config = encode(rule.public())
            if not old:
                conn.execute(
                    """
                    INSERT INTO rules (rule_id,symbol,version,active_from,config) VALUES (?,?,?,?,?)
                """,
                    (ulid(), rule.symbol, ulid(), today, config),
                )
                return
            previous = Rule.parse(json.loads(old["config"]))
            if previous == rule:
                return
            # A renamed company is still the same signal, including any pending catch-up.
            same_signal = replace(previous, name=rule.name) == rule
            conn.execute(
                """
                UPDATE rules SET config=?,version=?,active_from=?,last_result=? WHERE symbol=?
            """,
                (
                    config,
                    ulid(),
                    old["active_from"] if same_signal else today,
                    old["last_result"] if same_signal else None,
                    rule.symbol,
                ),
            )

    def remove(self, symbol: str, version: str, *, key: str | None = None) -> None:
        if not isinstance(symbol, str) or not isinstance(version, str):
            raise ValueError("缺少股票代码或规则版本")
        with self.connection(write=True) as conn:
            if not claim_edit(conn, "remove", symbol, {"symbol": symbol, "version": version}, key):
                return
            deleted = conn.execute("DELETE FROM rules WHERE symbol=? AND version=?", (symbol, version))
            if not deleted.rowcount:
                raise Conflict()

    def record(
        self, day: str, results: list[dict], channels: dict, checked_at: str, *, previous_day: str | None = None
    ) -> bool:
        """Commit observations, crossing state and the delivery queue together."""
        with self.connection(write=True) as conn:
            latest = conn.execute("SELECT COALESCE(MAX(trade_date), '') FROM reports").fetchone()[0]
            if latest >= day or (previous_day is not None and latest != previous_day):
                return False
            active_versions = {
                row["version"]
                for row in conn.execute("SELECT version,config FROM rules WHERE active_from<=?", (day,))
                if json.loads(row["config"])["enabled"]
            }
            if active_versions != {item["version"] for item in results}:
                raise Conflict()
            report_id = ulid()
            conn.execute(
                "INSERT INTO reports(report_id,trade_date,checked_at,results) VALUES (?,?,?,?)",
                (report_id, day, checked_at, encode(results)),
            )
            for result in results:
                cursor = conn.execute(
                    "UPDATE rules SET last_result=? WHERE symbol=? AND version=?",
                    (encode(result), result["symbol"], result["version"]),
                )
                if not cursor.rowcount:
                    raise Conflict()
            if any(item["notify"] for item in results):
                conn.executemany(
                    """
                    INSERT INTO notifications(notification_id,report_id,channel,status) VALUES (?,?,?, 'pending')
                """,
                    [(ulid(), report_id, channel) for channel in channels],
                )
            return True

    def pending(self) -> list[dict]:
        with self.connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    """
                SELECT n.notification_id, n.channel, r.trade_date, r.results
                FROM notifications n JOIN reports r ON r.report_id=n.report_id
                WHERE n.status IN ('pending','failed') OR (n.status='sending' AND n.lease_until <= unixepoch())
                ORDER BY n.id
            """
                )
            ]

    def claim_delivery(self, notification_id: str) -> bool:
        with self.connection(write=True) as conn:
            return bool(
                conn.execute(
                    """
                UPDATE notifications SET status='sending',lease_until=unixepoch()+300
                WHERE notification_id=? AND (status IN ('pending','failed')
                    OR (status='sending' AND lease_until<=unixepoch()))
            """,
                    (notification_id,),
                ).rowcount
            )

    def mark_delivery(self, notification_id: str, status: str):
        with self.connection(write=True) as conn:
            conn.execute("UPDATE notifications SET status=? WHERE notification_id=?", (status, notification_id))

    def last_run(self) -> dict | None:
        with self.connection() as conn:
            row = conn.execute("SELECT payload FROM runs ORDER BY id DESC LIMIT 1").fetchone()
            return json.loads(row[0]) if row else None

    def record_run(self, result: dict) -> None:
        with self.connection(write=True) as conn:
            conn.execute("INSERT INTO runs(run_id,payload) VALUES (?,?)", (ulid(), encode(result)))
            conn.execute("DELETE FROM runs WHERE id <= (SELECT MAX(id) - 30 FROM runs)")
