"""Dated, non-adjusted closes only. Network boundaries are replaced with fixtures."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from modules.market_data.close import CloseMarket


DAY = "2026-12-11"


class QuoteFeed:
    def __init__(self):
        self.rows = [["2026-12-10", "11", "11.1", "12", "11", "900"],
                     [DAY, "11.01", "11.120", "11.5", "11.0", "1700"]]
        self.details = [dict(SECURITY_CODE="000001", SECUCODE="000001.SZ", SECURITY_NAME_ABBR="平安银行",
                             TRADE_DATE=DAY + " 00:00:00", CLOSE_PRICE="11.12", PE_TTM="7.01458",
                             PE_LAR="99", PB_MRQ="0.807")]
        self.params = []

    def __call__(self, url):
        query = parse_qs(urlsplit(url).query)
        if "param" in query:
            key = query["param"][0].split(",")[0]
            self.params.append(query["param"][0])
            return {"code": 0, "data": {key: {"day": self.rows, "qfqday": [[DAY, 0, 3, 0, 0, 5]]}}}
        return {"success": True, "result": {"data": self.details}}


class CloseMarketTests(unittest.TestCase):
    def setUp(self):
        self.feed = QuoteFeed()
        self.market = CloseMarket(fetch=self.feed)

    def test_only_confirmed_index_sessions_in_range_are_checked(self):
        self.feed.rows += [["2026-12-12", "11", "11.2", "11", "11", "0"]]
        self.assertEqual(self.market.sessions(DAY, "2026-12-13"), [DAY])
        self.assertTrue(self.feed.params[0].startswith("sh000001,day,"))
    def test_uses_exact_unadjusted_close_and_same_day_ttm_and_pb(self):
        quotes = self.market.closes("000001", [DAY])
        self.assertEqual(self.feed.params, ["sz000001,day,2026-12-11,2026-12-11,100,"])
        result = quotes[DAY]
        self.assertEqual(result["priceCent"], "1112")
        self.assertEqual(result["pe"], "7.01458")
        self.assertEqual(result["pb"], "0.807")
        self.assertEqual(result["date"], DAY)
        self.assertIn("东方财富", result["source"])
        self.assertEqual(result["symbol"], "000001")
    def test_discard_mismatched_metrics_halt_stale_close_and_fractional_cent(self):
        self.feed.details[0].update(SECURITY_CODE="600036", SECUCODE="600036.SH")
        result = self.market.closes("000001", [DAY])[DAY]
        self.assertIsNone(result["pe"])
        self.assertIsNone(result["pb"])
        self.assertEqual(result["priceCent"], "1112")
        self.feed.details[0].update(SECURITY_CODE="000001", SECUCODE="000001.SZ", CLOSE_PRICE="11.13")
        self.assertIn("不一致", self.market.closes("000001", [DAY])[DAY]["problem"])
        self.feed.rows[-1][2] = "11.129"
        self.assertIn("无效", self.market.closes("000001", [DAY])[DAY]["problem"])
        self.feed.rows[-1][5] = "0"
        self.assertIn("停牌", self.market.closes("000001", [DAY])[DAY]["problem"])
        self.feed.rows.pop()
        self.assertNotIn(DAY, self.market.closes("000001", [DAY]))
    def test_outage_or_older_valuation_keeps_only_unadjusted_price(self):
        self.feed.details[0]["TRADE_DATE"] = "2026-12-10"
        self.assertIsNone(self.market.closes("000001", [DAY])[DAY]["pb"])
        def outage(url):
            if "eastmoney" in url:
                raise TimeoutError("late response")
            return self.feed(url)
        result = CloseMarket(fetch=outage).closes("000001", [DAY])[DAY]
        self.assertEqual(result["priceCent"], "1112")
        self.assertIsNone(result["pe"])
        self.assertNotIn("东方财富", result["source"])
    def test_tushare_can_supply_calendar_unadjusted_daily_and_same_session_daily_basic(self):
        class Tushare:
            def query(self, api_name, params, fields):
                if api_name == "trade_cal":
                    return [{"cal_date": "20261211", "is_open": 1}, {"cal_date": "20261212", "is_open": 0}]
                if api_name == "daily":
                    return [dict(ts_code="000001.SZ", trade_date="20261211", vol=430, close=11.12)]
                if api_name == "daily_basic":
                    return [dict(ts_code="000001.SZ", trade_date="20261211", pe=30, pe_ttm=7.1, pb=1.2, close=11.12)]
                raise AssertionError(api_name)
        def unavailable(url):
            raise OSError()
        market = CloseMarket(fetch=unavailable, tushare=Tushare())
        self.assertEqual(market.sessions(DAY, "2026-12-12"), [DAY])
        result = market.closes("000001", [DAY])[DAY]
        self.assertEqual((result["pe"], result["pb"], result["priceCent"]), ("7.1", "1.2", "1112"))
        self.assertIn("Tushare", result["source"])
    def test_missing_volume_is_retryable_but_confirmed_zero_is_not(self):
        for raw in (None, "invalid", "-1", "NaN", ""):
            with self.subTest(raw=raw):
                self.feed.rows[-1][5] = raw
                result = self.market.closes("000001", [DAY])[DAY]
                self.assertNotIn("停牌", result["problem"])
                self.assertTrue(result["retryable"])
        self.feed.rows[-1][5] = "0.000"
        result = self.market.closes("000001", [DAY])[DAY]
        self.assertIn("停牌", result["problem"])
        self.assertFalse(result["retryable"])
