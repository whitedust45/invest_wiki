"""Pure evaluation of a single rule and a dated close, with exact decimals."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation


METRICS = {"pe": "PE-TTM", "pb": "PB", "priceCent": "收盘价"}
A_SHARE = re.compile(r"(?:000|001|002|003|300|301|600|601|603|605|688)[0-9]{3}")


def parse_limit(key: str, raw: object) -> str:
    pattern = r"[0-9]{1,12}" if key == "priceCent" else r"[0-9]{1,9}(?:\.[0-9]{1,8})?"
    if not isinstance(raw, str) or not re.fullmatch(pattern, raw) or Decimal(raw) <= 0:
        raise ValueError(f"{METRICS[key]} 阈值必须为正数，价格以分传入，估值最多 8 位小数")
    return format(Decimal(raw).normalize(), "f")


@dataclass(frozen=True)
class Rule:
    symbol: str
    name: str
    limits: dict[str, dict[str, str]]
    mode: str = "any"
    repeat: str = "daily"
    enabled: bool = True

    @classmethod
    def parse(cls, data: dict) -> "Rule":
        if not isinstance(data, dict):
            raise ValueError("规则应为对象")
        symbol = data.get("symbol")
        if not isinstance(symbol, str) or not A_SHARE.fullmatch(symbol):
            raise ValueError("请输入沪深 A 股的六位股票代码")
        name = data.get("name") or symbol
        if not isinstance(name, str) or not name.isprintable() or len(name) > 32:
            raise ValueError("股票名称请使用 32 个以内的可见字符")
        mode, repeat = data.get("mode", "any"), data.get("repeat", "daily")
        enabled = data.get("enabled", True)
        if mode not in ("any", "all") or repeat not in ("daily", "crossing") or type(enabled) is not bool:
            raise ValueError("组合条件、提醒频率或启用状态无效")
        limits = data.get("limits")
        if not isinstance(limits, dict) or not limits or not limits.keys() <= METRICS.keys():
            raise ValueError("请设置 PE-TTM、PB 或收盘价的至少一个阈值")
        clean = {}
        for key in (item for item in METRICS if item in limits):
            values = limits[key]
            if not isinstance(values, dict) or not values or not values.keys() <= {"low", "high"}:
                raise ValueError(f"请填写 {METRICS[key]} 的上限或下限")
            bounds = {side: parse_limit(key, raw) for side, raw in values.items()}
            if len(bounds) == 2 and Decimal(bounds["low"]) >= Decimal(bounds["high"]):
                raise ValueError(f"{METRICS[key]} 下限须小于上限")
            clean[key] = bounds
        return cls(symbol, name.strip() or symbol, clean, mode, repeat, enabled)

    def public(self) -> dict:
        return asdict(self)


def finite(raw: object) -> Decimal | None:
    try:
        value = Decimal(str(raw))
        return value if value.is_finite() else None
    except InvalidOperation:
        return None


def invalid_close(rule: Rule, quote: dict | None, day: str) -> tuple[str, bool]:
    """A known zero-volume day is final. Other missing observations may still arrive."""
    if not rule.enabled:
        return "已暂停", False
    if not quote:
        return "暂无当天收盘数据，可能停牌或数据延迟", True
    if quote.get("symbol") != rule.symbol or quote.get("date") != day:
        return "交易日期或代码不一致", True
    if quote.get("problem"):
        return quote["problem"], quote.get("retryable", True)
    if not quote.get("source"):
        return "缺少数据来源", True
    volume = finite(quote.get("volume"))
    if volume is None or volume < 0:
        return "缺少有效成交量", True
    if volume == 0:
        return "零成交，可能停牌", False
    if not re.fullmatch(r"[1-9][0-9]{0,11}", str(quote.get("priceCent"))):
        return "收盘价无效", True
    return "", False


def evaluate(rule: Rule, quote: dict | None, day: str, previous: bool | None = None) -> dict:
    problem, retryable = invalid_close(rule, quote, day)
    if problem:
        return {
            "quote": None,
            "hit": None,
            "notify": False,
            "nextState": previous,
            "matched": [],
            "reason": problem,
            "retryable": retryable,
        }
    matched, missing = [], []
    for key, limits in rule.limits.items():
        value = finite(quote.get(key))
        if value is None or value <= 0:
            retryable |= value is None
            missing.append(METRICS[key])
        elif ("low" in limits and value <= Decimal(limits["low"])) or (
            "high" in limits and value >= Decimal(limits["high"])
        ):
            matched.append(key)
    if rule.mode == "any":
        hit = True if matched else None if missing else False
    elif len(matched) + len(missing) < len(rule.limits):
        hit = False
    else:
        hit = None if missing else True
    reason = "、".join(missing) + " 缺失或非正" if missing else ""
    return {
        "quote": quote,
        "hit": hit,
        "matched": matched,
        "reason": reason,
        "retryable": hit is None and retryable,
        "notify": hit is True and (rule.repeat == "daily" or previous is not True),
        "nextState": previous if hit is None else hit,
    }
