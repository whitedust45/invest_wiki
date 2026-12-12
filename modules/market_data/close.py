"""Unadjusted Shanghai/Shenzhen closes and daily valuation evidence for personal alerts."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .providers import MarketDataError, iso_date, ts_code_for_symbol

FEED_ERRORS = (
    HTTPException,
    OSError,
    ValueError,
    KeyError,
    TypeError,
    IndexError,
    AttributeError,
    MarketDataError,
)


def fetch_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urlopen(request, timeout=12) as response:
        return json.loads(response.read(1_000_000), parse_float=Decimal)


def number(value) -> Decimal | None:
    try:
        amount = Decimal(str(value))
        # Bound formatting and keep cent conversions exact under Decimal's default precision.
        if not amount.is_finite() or abs(amount.adjusted()) > 24 or len(amount.as_tuple().digits) > 26:
            return None
        return amount
    except InvalidOperation:
        return None


def in_range(day: str, start: str, end: str) -> bool:
    try:
        return start <= day <= end and date.fromisoformat(day).weekday() < 5
    except (TypeError, ValueError):
        return False


class CloseMarket:
    def __init__(self, fetch=fetch_json, tushare=None):
        self.fetch = fetch
        self.tushare = tushare

    def _days(self, code: str, start: str, end: str) -> dict:
        url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,{start},{end},100,"
        response = self.fetch(url)
        if response.get("code") != 0:
            raise MarketDataError("未确认日线请求成功")
        data = response["data"][code]
        return {row[0]: row for row in data.get("day", []) if len(row) >= 6 and in_range(row[0], start, end)}

    def sessions(self, start: str, end: str) -> list[str]:
        try:
            bars = self._days("sh000001", start, end)
        except FEED_ERRORS:
            if not self.tushare:
                raise
            bars = {}
        days = {day for day, row in bars.items() if (number(row[5]) or 0) > 0}
        if self.tushare and end not in days:
            params = {"exchange": "SSE", "start_date": start.replace("-", ""), "end_date": end.replace("-", "")}
            for row in self.tushare.query("trade_cal", params, "cal_date,is_open"):
                day = iso_date(row.get("cal_date"))
                if str(row.get("is_open")) == "1" and in_range(day, start, end):
                    days.add(day)
        return sorted(days)

    def _values(self, symbol: str, start: str, end: str) -> dict:
        query = urlencode(
            {
                "reportName": "RPT_VALUEANALYSIS_DET",
                "columns": "SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,TRADE_DATE,PE_TTM,PB_MRQ,CLOSE_PRICE",
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": "100",
                "pageNumber": "1",
                "source": "WEB",
                "client": "WEB",
                "filter": f"""(SECURITY_CODE="{symbol}")(TRADE_DATE>='{start}')(TRADE_DATE<='{end}')""",
            }
        )
        response = self.fetch("https://datacenter-web.eastmoney.com/api/data/v1/get?" + query)
        if response.get("success") is not True or response.get("code", 0) != 0:
            raise MarketDataError("未确认估值请求成功")
        values = {}
        code = ts_code_for_symbol(symbol)
        for row in response["result"]["data"]:
            if row.get("SECUCODE") != code or row.get("SECURITY_CODE") != symbol:
                continue
            try:
                day = datetime.fromisoformat(row.get("TRADE_DATE")).date().isoformat()
            except (TypeError, ValueError):
                continue
            if in_range(day, start, end):
                values[day] = {
                    "price": row.get("CLOSE_PRICE"),
                    "pe": row.get("PE_TTM"),
                    "pb": row.get("PB_MRQ"),
                    "name": row.get("SECURITY_NAME_ABBR"),
                    "source": "东方财富",
                }
        return values

    def closes(self, symbol: str, sessions: list[str]) -> dict[str, dict]:
        start, end = min(sessions), max(sessions)
        code = ts_code_for_symbol(symbol)[-2:].lower() + symbol
        try:
            bars = self._days(code, start, end)
        except FEED_ERRORS:
            bars = {}
        primary_days = set(bars)
        try:
            values = self._values(symbol, start, end)
        except FEED_ERRORS:
            values = {}
        if self.tushare:
            self._fill_from_tushare(symbol, sessions, bars, values)
        results = {}
        for day in sessions:
            if day not in bars:
                continue
            bar, detail = bars[day], values.get(day)
            problem = ""
            price = number(bar[2])
            volume = number(bar[5])
            if volume is None or volume < 0:
                problem = "缺少有效成交量"
            elif volume == 0:
                problem = "零成交，可能停牌"
            elif not price or price < 0 or price * 100 != int(price * 100):
                problem = "收盘价无效"
            elif detail and price != number(detail["price"]):
                problem = "行情源收盘价不一致"
            if problem:
                results[day] = {"date": day, "symbol": symbol, "problem": problem, "retryable": volume != 0}
                continue
            results[day] = {
                "date": day,
                "symbol": symbol,
                "priceCent": str(int(price * 100)),
                "volume": str(bar[5]),
                "pe": None,
                "pb": None,
                "source": "腾讯日线" if day in primary_days else "Tushare 日线",
            }
            if detail:
                results[day]["source"] += " · " + detail["source"]
                results[day]["name"] = detail.get("name")
                for key in ("pe", "pb"):
                    value = number(detail.get(key))
                    if value is not None:
                        results[day][key] = format(value, "f")
        return results

    def _fill_from_tushare(self, symbol, sessions, bars, values):
        code = ts_code_for_symbol(symbol)
        params = {
            "ts_code": code,
            "start_date": min(sessions).replace("-", ""),
            "end_date": max(sessions).replace("-", ""),
        }
        for endpoint, target, fields in (
            ("daily", bars, "ts_code,trade_date,close,vol"),
            ("daily_basic", values, "ts_code,trade_date,close,pe_ttm,pb"),
        ):
            needed = set(sessions).difference(target)
            if endpoint == "daily_basic":
                needed.update(
                    day
                    for day in sessions
                    if day in values and any(number(values[day].get(key)) is None for key in ("pe", "pb"))
                )
            if not needed:
                continue
            try:
                for row in self.tushare.query(endpoint, params, fields):
                    day = iso_date(row.get("trade_date"))
                    if row.get("ts_code") != code or day not in needed:
                        continue
                    if endpoint == "daily":
                        bars[day] = [day, None, row["close"], None, None, row["vol"]]
                    elif day not in values:
                        values[day] = {
                            "price": row["close"],
                            "pe": row.get("pe_ttm"),
                            "pb": row.get("pb"),
                            "source": "Tushare daily_basic",
                        }
                    else:
                        self._complete_ratios(values[day], row)
                    needed.remove(day)
            except FEED_ERRORS:
                continue

    @staticmethod
    def _complete_ratios(detail, row):
        # Never override an observed loss or mix estimates for different closes.
        if number(detail["price"]) is None or number(detail["price"]) != number(row.get("close")):
            return
        missing = {
            key: row[field]
            for key, field in (("pe", "pe_ttm"), ("pb", "pb"))
            if number(detail.get(key)) is None and number(row.get(field)) is not None
        }
        if missing:
            detail.update(missing)
            detail["source"] += " · Tushare daily_basic"
