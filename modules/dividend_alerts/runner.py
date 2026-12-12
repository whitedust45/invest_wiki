"""Check confirmed sessions in order and publish one daily report."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone

from modules.market_data.api import FEED_ERRORS
from .rules import METRICS, Rule, evaluate
from .store import AlertStore, Conflict

CHINA = timezone(timedelta(hours=8))
CUTOFF = time(16, 30)


def display_value(key: str, raw: str) -> str:
    if key != "priceCent":
        return raw
    yuan, cents = divmod(int(raw), 100)
    return f"¥{yuan}.{cents:02d}"


def digest(day: str, results: list[dict]) -> tuple[str, str]:
    lines = []
    for item in results:
        if not item["notify"]:
            continue
        quote = item["quote"]
        reasons = []
        for key in item["matched"]:
            limits = item["limits"][key]
            threshold = " 或 ".join(
                ("≤" if side == "low" else "≥") + display_value(key, limit) for side, limit in limits.items()
            )
            reasons.append(f"{METRICS[key]} {display_value(key, quote[key])}（{threshold}）")
        lines.append(f'{item["name"]} {item["symbol"]} · {"，".join(reasons)} · {quote["source"]}')
    return f"红利收盘提醒 · {day} · {len(lines)} 只命中", "\n".join(lines)


def deliver(store: AlertStore, channels: dict):
    for row in store.pending():
        send = channels.get(row["channel"])
        if not send or not store.claim_delivery(row["notification_id"]):
            continue
        try:
            send(*digest(row["trade_date"], json.loads(row["results"])))
        except Exception:  # A channel failure must not block the others or leak a token in a URL.
            store.mark_delivery(row["notification_id"], "failed")
        else:
            store.mark_delivery(row["notification_id"], "sent")


def check(store: AlertStore, market, channels: dict, now: datetime) -> dict:
    now = now.astimezone(CHINA)
    try:
        # An overlapping catch-up can advance the crossing state while quotes are in flight.
        # Reload once from the new committed close. A busy host can retry on its next trigger.
        for _ in range(2):
            result = _collect(store, market, channels, now)
            if result is not None:
                break
        else:
            result = {"status": "waiting", "reason": "其他检查仍在写入记录，下一轮继续补查"}
    except Conflict:
        result = {"status": "waiting", "reason": "检查期间规则有变化，下一轮重新核对"}
    except FEED_ERRORS:
        result = {"status": "error", "reason": "交易日或行情源暂不可用，将在下次运行时重试"}
    finally:
        deliver(store, channels)
    result["checkedAt"] = now.isoformat(timespec="seconds")
    if result["status"] not in {"early", "done"}:
        store.record_run(result)
    return result


def fetch_batch(market, sessions: list[str], rules: list[dict]) -> dict:
    def load(symbol):
        try:
            return symbol, market.closes(symbol, sessions)
        except FEED_ERRORS:
            return symbol, {
                day: {"date": day, "symbol": symbol, "problem": "行情源暂不可用", "retryable": True}
                for day in sessions
            }

    symbols = [item["symbol"] for item in rules if item["activeFrom"] <= sessions[-1]]
    # Keep Tushare's quota limiter serialized; cap parallel public lookups for a personal list.
    workers = 1 if getattr(market, "tushare", None) else 4
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return dict(executor.map(load, symbols))


def _collect(store, market, channels, now) -> dict | None:
    # Read the date before loading rules. record() checks it in the write transaction.
    previous_day = store.latest_day()
    rules = [item for item in store.rules() if item["enabled"]]
    if not rules:
        return {"status": "empty"}
    last = now.date() if now.time() >= CUTOFF else now.date() - timedelta(days=1)
    while last.weekday() >= 5:
        last -= timedelta(days=1)
    start = date.fromisoformat(min(item["activeFrom"] for item in rules))
    if previous_day:
        start = max(start, date.fromisoformat(previous_day) + timedelta(days=1))
    if last < start:
        return {"status": "done" if previous_day else "early"}
    checked = []
    missing = []
    gaps = []

    def waiting(results):
        pending = "、".join(r["symbol"] for r in results if r["retryable"])
        return {
            "status": "waiting",
            "dates": checked,
            "reason": f"{results[0]['date']} {pending} 数据待确认，稍后自动重试",
            "results": results,
        }

    while start <= last:
        end = min(start + timedelta(days=59), last)
        sessions = sorted(set(market.sessions(start.isoformat(), end.isoformat())))
        start = end + timedelta(days=1)
        if not sessions:
            continue
        bars = fetch_batch(market, sessions, rules)
        for day in sessions:
            results = []
            for item in rules:
                if item["activeFrom"] > day:
                    continue
                quote = bars[item["symbol"]].get(day)
                previous = (item["last"] or {}).get("nextState")
                rule = Rule.parse(item)
                result = evaluate(rule, quote, day, previous)
                item["last"] = result
                results.append({**rule.public(), "version": item["version"], "date": day, **result})
            pending = sum(r["retryable"] for r in results)
            if pending and day == now.date().isoformat() and now.time() < time(20, 30):
                return waiting(results)
            # Keep trailing outages open even on a weekend or after a restart.
            # A later confirmed session lets us advance past historical gaps in order.
            gaps.append((day, results))
            if pending == len(results):
                continue
            for date_key, observations in gaps:
                if not store.record(
                    date_key,
                    observations,
                    channels,
                    now.isoformat(timespec="seconds"),
                    previous_day=previous_day,
                ):
                    return None
                previous_day = date_key
                checked.append(date_key)
                missing.extend(f"{date_key} {r['symbol']}" for r in observations if r["hit"] is None)
            gaps.clear()
    if gaps:
        return waiting(gaps[0][1])
    if missing:
        return {
            "status": "partial",
            "dates": checked,
            "reason": "、".join(missing) + " 数据未确认，详见检查记录",
        }
    if not checked:
        return {"status": "unconfirmed", "reason": "暂无新交易日数据，可能休市或行情延迟"}
    return {"status": "checked", "dates": checked}
