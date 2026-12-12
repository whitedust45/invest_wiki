"""Single-user local interface. No network requests when merely viewing or editing rules."""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import date, datetime, timedelta

from modules.market_data.close import FEED_ERRORS, CloseMarket
from modules.market_data.providers import SYNC_ENV_FILE, TushareProClient, read_env_file
from .delivery import channels
from .rules import Rule, evaluate
from .runner import CHINA, CUTOFF, check
from .store import AlertStore, Conflict, candidates, data_dir


def configuration() -> dict:
    private = data_dir() / "notifications.env"
    settings = read_env_file(private)
    for key in ("TUSHARE_TOKEN", "ALERT_PUSHPLUS_TOKEN", "ALERT_SMTP_HOST", "ALERT_SMTP_PORT",
                "ALERT_SMTP_USER", "ALERT_SMTP_PASSWORD", "ALERT_SMTP_TO"):
        if key in os.environ:
            settings[key] = os.environ[key]
    if not settings.get("TUSHARE_TOKEN"):
        settings["TUSHARE_TOKEN"] = read_env_file(SYNC_ENV_FILE).get("TUSHARE_TOKEN")
    return settings


def make_market(config: dict) -> CloseMarket:
    token = config.get("TUSHARE_TOKEN")
    return CloseMarket(tushare=TushareProClient(token) if token else None)


def scheduled_check() -> dict:
    config = configuration()
    return check(AlertStore(), make_market(config), channels(config), datetime.now(CHINA))


def preview(rule: Rule, market: CloseMarket, now: datetime) -> dict:
    end = now.date() if now.time() >= CUTOFF else now.date() - timedelta(days=1)
    unavailable = {"ok": False, "status": 503, "message": "近期收盘数据暂不可用，请稍后再试"}
    try:
        dates = market.sessions((end - timedelta(days=30)).isoformat(), end.isoformat())
        if not dates:
            return unavailable
        day = max(dates)
        quote = market.closes(rule.symbol, [day]).get(day)
    except FEED_ERRORS:
        return unavailable
    result = evaluate(rule, quote, day)
    return {"ok": True, "preview": {**result, "date": day, "symbol": rule.symbol, "notify": False}}


def request(action: str, data=None, *, now: datetime | None = None) -> dict:
    """The UI and local Java bridge may edit rules but may never send notifications."""
    try:
        if data is not None and not isinstance(data, dict):
            raise ValueError("请求应为对象")
        data = data or {}
        now = (now or datetime.now(CHINA)).astimezone(CHINA)
        config = configuration()
        if action == "preview":
            return preview(Rule.parse(data), make_market(config), now)
        store = AlertStore()
        cursor, limit = "", 30
        key = data.get("_requestId")
        if action == "save":
            store.save(data, now.date().isoformat(), key=key)
        elif action == "remove":
            store.remove(data.get("symbol"), data.get("version"), key=key)
        elif action == "status":
            cursor = data.get("cursor", "")
            size = data.get("limit", "30")
            if (not isinstance(cursor, str) or not isinstance(size, str)
                    or not re.fullmatch(r"[0-9]{1,2}", size) or not 1 <= int(size) <= 30):
                raise ValueError("每次可读取 1 至 30 个交易日")
            if cursor:
                try:
                    if date.fromisoformat(cursor).isoformat() != cursor:
                        raise ValueError()
                except ValueError:
                    raise ValueError("历史记录游标无效") from None
            limit = int(size)
        else:
            raise ValueError("不支持的监控操作")
        history = store.history(limit + 1, cursor)
        return {
            "ok": True, "rules": store.rules(), "history": history[:limit], "lastRun": store.last_run(),
            "nextCursor": history[limit - 1]["date"] if len(history) > limit else None,
            "candidates": candidates(), "channels": list(channels(config)),
        }
    except Conflict as error:
        return {"ok": False, "status": 409, "message": str(error)}
    except (OSError, sqlite3.Error, UnicodeError):
        return {"ok": False, "status": 503, "message": "无法访问本机监控数据，请检查目录和文件权限"}
    except ValueError as error:
        return {"ok": False, "status": 400, "message": str(error)}
