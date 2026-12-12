"""Private SQLite store shared by the local CLI and the two user interfaces."""
from __future__ import annotations

import json
import os
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from modules.market_data.watchlist import ROOT, extract_high_dividend_instruments
from .rules import A_SHARE, Rule


def data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return Path(os.environ.get("INVEST_ALERT_HOME") or base / "InvestWiki" / "alerts")


def candidates() -> list[dict]:
    """Only names and codes cross this boundary. Never use a Wiki valuation as a close."""
    source = ROOT / "apps/dashboard/data/dividend-watchlist-defaults.json"
    try:
        items = json.loads(source.read_text(encoding="utf-8")).get("universe", [])
    except (OSError, ValueError):
        items = []
    by_symbol = {}
    for item in [*extract_high_dividend_instruments(ROOT), *items]:
        symbol = item.get("symbol", "")
        if A_SHARE.fullmatch(symbol):
            by_symbol.setdefault(symbol, {"symbol": symbol, "name": item["name"]})
    return list(by_symbol.values())


class Conflict(ValueError):
    def __init__(self):
        super().__init__("这条规则已在其他窗口修改，请刷新后再试")


def ulid() -> str:
    alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    value = ((time.time_ns() // 1_000_000) << 80) | secrets.randbits(80)
    return "".join(alphabet[(value >> shift) & 31] for shift in range(125, -1, -5))


def encode(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class AlertStore:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "alerts.sqlite3"
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS rules (
                    id INTEGER PRIMARY KEY, rule_id TEXT UNIQUE NOT NULL, symbol TEXT UNIQUE NOT NULL,
                    version TEXT NOT NULL, active_from TEXT NOT NULL, config TEXT NOT NULL, last_result TEXT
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
            """)

    @contextmanager
    def connection(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=10)) as conn, conn:
            conn.row_factory = sqlite3.Row
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn

    def rules(self) -> list[dict]:
        with self.connection() as conn:
            return [{**json.loads(row["config"]), "version": row["version"],
                     "activeFrom": row["active_from"], "last": json.loads(row["last_result"] or "null")}
                    for row in conn.execute("SELECT * FROM rules ORDER BY id")]

    def history(self, limit=30) -> list[dict]:
        with self.connection() as conn:
            return [{"date": row["trade_date"], "checkedAt": row["checked_at"],
                     "results": json.loads(row["results"]),
                     "delivery": dict(conn.execute(
                         "SELECT channel,status FROM notifications WHERE report_id=?", (row["report_id"],)))}
                    for row in conn.execute("SELECT * FROM reports ORDER BY trade_date DESC LIMIT ?", (limit,))]
    def save(self, data: dict, today: str) -> None:
        rule = Rule.parse(data)
        with self.connection(write=True) as conn:
            old = conn.execute("SELECT * FROM rules WHERE symbol=?", (rule.symbol,)).fetchone()
            if data.get("version") != (old["version"] if old else None):
                raise Conflict()
            config = encode(rule.public())
            if not old:
                conn.execute("""
                    INSERT INTO rules (rule_id,symbol,version,active_from,config) VALUES (?,?,?,?,?)
                """, (ulid(), rule.symbol, ulid(), today, config))
            elif Rule.parse(json.loads(old["config"])) != rule:
                conn.execute("""
                    UPDATE rules SET config=?,version=?,active_from=?,last_result=NULL WHERE symbol=?
                """, (config, ulid(), today, rule.symbol))

    def remove(self, symbol: str, version: str) -> None:
        if not isinstance(symbol, str) or not isinstance(version, str):
            raise ValueError("缺少股票代码或规则版本")
        with self.connection(write=True) as conn:
            deleted = conn.execute("DELETE FROM rules WHERE symbol=? AND version=?", (symbol, version))
            if not deleted.rowcount:
                raise Conflict()
    def record(self, day: str, results: list[dict], channels: dict, checked_at: str) -> bool:
        """Commit observations, crossing state and the delivery queue together."""
        with self.connection(write=True) as conn:
            if conn.execute("SELECT 1 FROM reports WHERE trade_date >= ?", (day,)).fetchone():
                return False
            active_versions = {row["version"] for row in conn.execute(
                "SELECT version,config FROM rules WHERE active_from<=?", (day,))
                if json.loads(row["config"])["enabled"]}
            if active_versions != {item["version"] for item in results}:
                raise Conflict()
            report_id = ulid()
            conn.execute("INSERT INTO reports(report_id,trade_date,checked_at,results) VALUES (?,?,?,?)",
                         (report_id, day, checked_at, encode(results)))
            for result in results:
                cursor = conn.execute("UPDATE rules SET last_result=? WHERE symbol=? AND version=?",
                                      (encode(result), result["symbol"], result["version"]))
                if not cursor.rowcount:
                    raise Conflict()
            if any(item["notify"] for item in results):
                conn.executemany("""
                    INSERT INTO notifications(notification_id,report_id,channel,status) VALUES (?,?,?, 'pending')
                """, [(ulid(), report_id, channel) for channel in channels])
            return True

    def pending(self) -> list[dict]:
        with self.connection() as conn:
            return [dict(row) for row in conn.execute("""
                SELECT n.notification_id, n.channel, r.trade_date, r.results
                FROM notifications n JOIN reports r ON r.report_id=n.report_id
                WHERE n.status IN ('pending','failed') OR (n.status='sending' AND n.lease_until <= unixepoch())
                ORDER BY n.id
            """)]

    def claim_delivery(self, notification_id: str) -> bool:
        with self.connection(write=True) as conn:
            return bool(conn.execute("""
                UPDATE notifications SET status='sending',lease_until=unixepoch()+300
                WHERE notification_id=? AND (status IN ('pending','failed')
                    OR (status='sending' AND lease_until<=unixepoch()))
            """, (notification_id,)).rowcount)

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
