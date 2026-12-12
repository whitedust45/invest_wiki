"""Public contracts for local dividend monitoring. No credentials or live writes."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from modules.dividend_alerts.rules import Rule, evaluate


DAY = "2026-12-11"


def condition(symbol="600036", **overrides):
    return {
        "symbol": symbol,
        "name": "示例公司",
        "limits": {
            "pe": {"low": "8"},
            "pb": {"high": "1.5"},
            "priceCent": {"low": "3712"},
        },
        **overrides,
    }


def quote(symbol="600036", **overrides):
    return {
        "symbol": symbol,
        "date": DAY,
        "source": "测试日线",
        "priceCent": "3899",
        "pe": "8.00001",
        "pb": "1.32",
        "volume": "120",
        **overrides,
    }


class RuleTests(unittest.TestCase):
    def test_an_exact_cny_cent_boundary_triggers_one_metric_by_default(self):
        rule = Rule.parse(condition())
        result = evaluate(rule, quote(priceCent="3712"), DAY)
        self.assertTrue(result["hit"])
        self.assertTrue(result["notify"])
        self.assertEqual(result["matched"], ["priceCent"])
        self.assertEqual(result["quote"]["source"], "测试日线")
        self.assertEqual(rule.mode, "any")
        self.assertEqual(rule.repeat, "daily")

    def test_only_enabled_mainland_equities_with_valid_limits_can_be_saved(self):
        for item in (
            condition("512890"),
            condition("200012"),
            condition("00700"),
            condition("sh600036"),
            condition("800001"),
            condition(enabled="no"),
            condition(limits={}),
            condition(limits={"roe": {"low": "1"}}),
            condition(limits={"pe": {"high": "-1"}}),
            condition(limits={"pe": {"low": "NaN"}}),
            condition(limits={"priceCent": {"high": 100}}),
            condition(limits={"priceCent": {"low": "100.5"}}),
            condition(mode="etc"),
            condition(limits={"pe": {"low": "3", "high": "3"}}),
            condition(limits={"pb": {"low": "4", "high": "3"}}),
        ):
            with self.subTest(item=item), self.assertRaises(ValueError):
                Rule.parse(item)
        self.assertEqual(Rule.parse({"symbol": "000001", "limits": {"pb": {"low": "0.81"}}}).name, "000001")

    def test_all_mode_and_unknown_metrics_follow_three_valued_logic(self):
        all_rule = Rule.parse(condition(mode="all"))
        self.assertFalse(evaluate(all_rule, quote(pe="8", pb="1.5"), DAY)["hit"])
        self.assertTrue(evaluate(all_rule, quote(pe="8", pb="1.5", priceCent="3712"), DAY)["hit"])
        for invalid in ("0", "-1", "Infinity", "", None, "NaN"):
            result = evaluate(all_rule, quote(pe=invalid, pb="1.5", priceCent="3712"), DAY)
            self.assertIsNone(result["hit"])
            self.assertFalse(result["notify"])
            self.assertIn("PE-TTM", result["reason"])
            self.assertTrue(evaluate(Rule.parse(condition()), quote(pe=invalid, pb="1.5"), DAY)["hit"])

    def test_stale_halted_or_wrong_equity_never_triggers(self):
        rule = Rule.parse(condition())
        for wrong in [
            quote(pe="1", date="2026-12-10"),
            quote(pe="1", symbol="000001"),
            quote(pe="1", volume="0"),
            quote(pe="1", volume=None),
            quote(pe="1", priceCent="0"),
            quote(pe="1", priceCent="0.5"),
            quote(pe="1", source=""),
            {},
            None,
        ]:
            with self.subTest(wrong=wrong):
                result = evaluate(rule, wrong, DAY)
                self.assertIsNone(result["hit"])
                self.assertFalse(result["notify"])
                self.assertTrue(result["reason"])
        self.assertFalse(evaluate(Rule.parse(condition(enabled=False)), quote(pe="1"), DAY)["notify"])

    def test_only_a_confirmed_recovery_rearms_crossing(self):
        rule = Rule.parse(condition(repeat="crossing"))
        previous = None
        decisions = []
        for pe in ("7", "6", None, "8", "9", "7"):
            result = evaluate(rule, quote(pe=pe), DAY, previous)
            decisions.append(result["notify"])
            previous = result["nextState"]
        self.assertEqual(decisions, [True, False, False, False, False, True])
        self.assertTrue(evaluate(Rule.parse(condition()), quote(pe="7"), DAY, True)["notify"])


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from modules.dividend_alerts.store import AlertStore

        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "test.sqlite3"
        self.store = AlertStore(self.path)

    def test_candidates_are_not_live_quotes_or_active_rules(self):
        from modules.dividend_alerts.store import candidates

        menu = candidates()
        self.assertIn({"symbol": "600036", "name": "招商银行"}, menu)
        self.assertTrue(all(set(item) == {"name", "symbol"} for item in menu))
        self.assertTrue(all(not item["symbol"].startswith(("5", "15", "2", "9")) for item in menu))
        self.assertEqual(self.store.rules(), [])
        self.assertEqual(self.store.history(), [])

    def test_second_editor_cannot_overwrite_or_remove_a_newer_revision(self):
        from modules.dividend_alerts.store import AlertStore, Conflict

        self.store.save(condition(), DAY)
        another = AlertStore(self.path)
        (original,) = another.rules()
        self.assertEqual(original["limits"]["priceCent"], {"low": "3712"})
        another.save({**original, "enabled": False}, DAY)
        with self.assertRaises(Conflict):
            self.store.save(original, DAY)
        with self.assertRaises(Conflict):
            self.store.remove(original["symbol"], original["version"])
        (current,) = self.store.rules()
        self.assertFalse(current["enabled"])
        self.store.remove(current["symbol"], current["version"])
        self.assertEqual(another.rules(), [])
        with self.assertRaises(Conflict):
            self.store.save(original, DAY)


class Sessions:
    def __init__(self, days=(DAY,)):
        self.days = days
        self.rows = {}
        self.requests = []

    def sessions(self, start, end):
        self.requests.append((start, end))
        return [day for day in self.days if start <= day <= end]

    def closes(self, symbol, sessions):
        return {d: self.rows.get((symbol, d), quote(symbol, date=d, pe="7")) for d in sessions}


class RecordingDelivery:
    def __init__(self):
        self.received = []
        self.broken = False

    def __call__(self, title, body):
        if self.broken:
            raise OSError("private service details")
        self.received.append((title, body))


class ScheduledTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from modules.dividend_alerts.store import AlertStore

        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "test.sqlite3"
        self.store = AlertStore(self.path)
        self.feed = Sessions()
        self.desktop = RecordingDelivery()
        self.channels = {"desktop": self.desktop}

    def run_at(self, when):
        from datetime import datetime
        from modules.dividend_alerts.runner import check

        return check(self.store, self.feed, self.channels, datetime.fromisoformat(when))

    def test_no_network_or_notification_until_enabled_and_after_close_china_time(self):
        self.assertEqual(self.run_at(DAY + "T16:30:00+08:00")["status"], "empty")
        self.store.save(condition(), DAY)
        self.assertEqual(self.run_at(DAY + "T08:29:59+00:00")["status"], "early")
        self.assertEqual(self.feed.requests, [])
        self.assertEqual(self.store.history(), [])
        self.assertFalse(self.desktop.received)

    def test_two_matches_produce_one_dated_summary_and_survive_restart(self):
        from modules.dividend_alerts.store import AlertStore

        self.store.save(condition(), DAY)
        self.store.save(condition("000001"), DAY)
        first = self.run_at(DAY + "T08:30:00+00:00")
        self.assertEqual(first["status"], "checked")
        self.store = AlertStore(self.path)
        self.run_at(DAY + "T18:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        title, message = self.desktop.received[0]
        self.assertIn(DAY, title)
        for detail in ("600036", "000001", "PE-TTM", "7", "≤", "8", "测试日线"):
            self.assertIn(detail, message)
        (report,) = self.store.history()
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(report["delivery"]["desktop"], "sent")
        self.assertEqual(self.store.rules()[0]["last"]["date"], DAY)

    def test_catch_up_is_ordered_respects_activation_and_only_checks_new_trading_days(self):
        days = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", DAY]
        self.feed = Sessions(days[::-1])
        self.feed.rows[("600036", "2026-12-10")] = quote(date="2026-12-10", pe="10")
        self.store.save(condition(repeat="crossing"), "2026-12-08")
        self.store.save(condition("000001", enabled=False), DAY)
        self.run_at("2026-12-13T09:05:00+08:00")
        self.assertEqual([r["date"] for r in self.store.history()], days[:0:-1])
        self.assertEqual([r["results"][0]["notify"] for r in self.store.history()], [True, False, False, True])
        self.assertEqual(len(self.desktop.received), 2)
        self.run_at("2026-12-14T09:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 2)
        self.assertEqual(len(self.feed.requests), 1)

    def test_missing_rows_delay_one_digest_until_the_retry_has_all_results(self):
        self.store.save(condition(), DAY)
        self.store.save(condition("000001"), DAY)
        self.feed.rows[("000001", DAY)] = None
        waiting = self.run_at(DAY + "T16:30:00+08:00")
        self.assertEqual(waiting["status"], "waiting")
        self.assertIn("000001", waiting["reason"])
        self.assertEqual(self.store.history(), [])
        self.assertEqual(self.desktop.received, [])
        del self.feed.rows[("000001", DAY)]
        self.run_at(DAY + "T17:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        self.assertIn("000001", self.desktop.received[0][1])
        self.assertIn("600036", self.desktop.received[0][1])

    def test_retries_only_failed_channel_without_echoing_configuration(self):
        phone = RecordingDelivery()
        phone.broken = True
        self.channels["phone"] = phone
        self.store.save(condition(), DAY)
        self.run_at(DAY + "T16:30:00+08:00")
        (report,) = self.store.history()
        self.assertEqual(report["delivery"], {"desktop": "sent", "phone": "failed"})
        self.assertNotIn("private service details", str(report))
        phone.broken = False
        self.run_at(DAY + "T17:00:00+08:00")
        self.run_at(DAY + "T18:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        self.assertEqual(len(phone.received), 1)
        self.assertEqual(self.store.history()[0]["delivery"]["phone"], "sent")

    def test_competing_processes_cannot_send_the_same_report_twice(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        started, release = Event(), Event()

        def blocked(title, body):
            started.set()
            release.wait(timeout=2)
            self.desktop(title, body)

        self.channels["desktop"] = blocked
        self.store.save(condition(), DAY)
        with ThreadPoolExecutor(2) as pool:
            one = pool.submit(self.run_at, DAY + "T16:30:00+08:00")
            self.assertTrue(started.wait(2))
            two = pool.submit(self.run_at, DAY + "T16:30:01+08:00")
            try:
                two.result(timeout=1)
            finally:
                release.set()
            one.result()
        self.assertEqual(len(self.desktop.received), 1)

    def test_final_retry_keeps_available_matches_and_unknowns_and_saves_a_status(self):
        self.store.save(condition(), DAY)
        self.store.save(condition("000001"), DAY)
        self.feed.rows[("000001", DAY)] = None
        self.run_at(DAY + "T20:45:00+08:00")
        (report,) = self.store.history()
        self.assertEqual(len(self.desktop.received), 1)
        self.assertNotIn("000001", self.desktop.received[0][1])
        self.assertIn("停牌", report["results"][1]["reason"])
        self.assertEqual(self.store.last_run()["status"], "partial")
        self.assertIn("000001", self.store.last_run()["reason"])

    def test_a_calendar_outage_is_retryable_and_never_becomes_a_holiday_or_a_hit(self):
        from unittest.mock import Mock

        self.store.save(condition(), DAY)
        self.feed.sessions = Mock(side_effect=TimeoutError("internal token"))
        result = self.run_at(DAY + "T17:30:00+08:00")
        self.assertEqual(result["status"], "error")
        self.assertNotIn("internal token", str(self.store.last_run()))
        self.assertEqual(self.store.history(), [])
        self.feed = Sessions([])
        self.assertEqual(self.run_at(DAY + "T18:30:00+08:00")["status"], "unconfirmed")
        self.assertEqual(self.desktop.received, [])
        self.feed = Sessions()
        self.run_at(DAY + "T19:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)

    def test_changes_between_fetch_and_commit_do_not_send_old_rule_notifications(self):
        self.store.save(condition(), DAY)

        def change(symbol, sessions):
            self.store.save(condition("000001"), DAY)
            return {DAY: quote(pe="7")}

        self.feed.closes = change
        result = self.run_at(DAY + "T17:30:00+08:00")
        self.assertEqual(result["status"], "waiting")
        self.assertFalse(self.store.history())
        self.assertFalse(self.desktop.received)

    def test_provider_failure_on_one_stock_does_not_block_others_at_final_check(self):
        self.store.save(condition(), DAY)
        self.store.save(condition("000001"), DAY)

        def partial(symbol, sessions):
            if symbol == "000001":
                raise TimeoutError("private connection")
            return {DAY: quote(pe="7")}

        self.feed.closes = partial
        self.run_at(DAY + "T20:45:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        self.assertNotIn("000001", self.desktop.received[0][1])
        self.assertEqual(self.store.last_run()["status"], "partial")
        self.assertNotIn("private connection", str(self.store.history()))

    def test_total_outage_stays_retryable_instead_of_recording_a_false_negative(self):
        self.store.save(condition(), DAY)
        self.feed.rows[("600036", DAY)] = None
        self.run_at(DAY + "T20:40:00+08:00")
        self.assertEqual(self.store.history(), [])
        self.feed = Sessions()
        self.run_at(DAY + "T21:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)

    def test_display_name_edit_preserves_pending_days_and_does_not_rearm_crossing(self):
        self.store.save(condition(repeat="crossing"), DAY)
        self.run_at(DAY + "T16:30:00+08:00")
        (original,) = self.store.rules()
        self.store.save({**original, "name": "我的标记"}, "2026-12-15")
        (changed,) = self.store.rules()
        self.assertNotEqual(original["version"], changed["version"])
        self.assertEqual(changed["activeFrom"], DAY)
        self.assertEqual(changed["last"]["date"], DAY)
        self.feed = Sessions([DAY, "2026-12-14", "2026-12-15"])
        self.run_at("2026-12-15T16:30:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        self.assertEqual(len(self.store.history()), 3)
        self.assertEqual(self.store.history()[0]["results"][0]["name"], "我的标记")
        self.assertEqual(self.store.history()[2]["results"][0]["name"], "示例公司")

    def test_catch_up_outage_is_not_a_completed_session_even_after_weekend(self):
        from unittest.mock import Mock

        self.store.save(condition(), DAY)
        self.feed.closes = Mock(side_effect=TimeoutError("secret"))
        failed = self.run_at("2026-12-13T09:05:00+08:00")
        self.assertEqual(failed["status"], "waiting")
        self.assertNotIn("secret", str(failed))
        self.assertEqual(self.store.history(), [])
        self.feed = Sessions()
        self.run_at("2026-12-13T10:00:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)
        self.assertIn(DAY, self.desktop.received[0][0])

    def test_invalid_volume_retries_and_delay_does_not_rearm_a_crossing(self):
        self.store.save(condition(), DAY)
        self.feed.rows[("600036", DAY)] = quote(volume=None)
        self.assertEqual(self.run_at(DAY + "T16:30:00+08:00")["status"], "waiting")
        self.assertFalse(self.store.history())
        self.feed = Sessions()
        self.run_at(DAY + "T17:15:00+08:00")
        self.assertEqual(len(self.desktop.received), 1)

    def test_known_nonpositive_pe_and_halt_are_final_even_without_other_stocks(self):
        self.store.save(condition(limits={"pe": {"low": "8"}}), DAY)
        self.store.save(condition("000001"), DAY)
        self.feed.rows[("600036", DAY)] = quote(pe="-2")
        self.feed.rows[("000001", DAY)] = quote("000001", volume="0")
        result = self.run_at(DAY + "T16:30:00+08:00")
        self.assertEqual(result["status"], "partial")
        (report,) = self.store.history()
        self.assertTrue(all(r["hit"] is None and not r["retryable"] for r in report["results"]))
        self.assertFalse(self.desktop.received)

    def test_retry_decision_is_independent_of_display_text(self):
        self.store.save(condition(), DAY)
        self.feed.rows[("600036", DAY)] = quote(problem="停牌状态尚不明确", retryable=True)
        self.assertEqual(self.run_at(DAY + "T16:30:00+08:00")["status"], "waiting")
        self.feed.rows[("600036", DAY)] = quote(problem="当日无交易", retryable=False)
        self.assertEqual(self.run_at(DAY + "T17:15:00+08:00")["status"], "partial")
        self.assertFalse(self.desktop.received)

    def test_gaps_do_not_block_newer_verified_sessions(self):
        self.store.save(condition(), DAY)
        self.feed = Sessions([DAY, "2026-12-14"])
        self.feed.rows[("600036", DAY)] = None
        self.run_at("2026-12-14T16:30:00+08:00")
        self.assertEqual([r["date"] for r in self.store.history()], ["2026-12-14", DAY])
        self.assertEqual(len(self.desktop.received), 1)
        self.assertIn("2026-12-14", self.desktop.received[0][0])

    def test_overlapping_catchups_use_the_committed_crossing_from_the_previous_close(self):
        from datetime import datetime
        from modules.dividend_alerts.runner import check
        from modules.dividend_alerts.store import AlertStore

        self.store.save(condition(repeat="crossing"), DAY)
        monday = "2026-12-14"
        self.feed = Sessions([DAY, monday])
        closes = self.feed.closes

        def overlap(symbol, sessions):
            # A second process confirms Friday while this one has only Monday's fresh quote.
            if DAY in sessions:
                check(
                    AlertStore(self.path),
                    Sessions([DAY]),
                    self.channels,
                    datetime.fromisoformat(monday + "T15:45:00+08:00"),
                )
                return {DAY: None, monday: quote(date=monday, pe="7")}
            return closes(symbol, sessions)

        self.feed.closes = overlap
        self.run_at(monday + "T16:30:00+08:00")
        self.assertEqual([row["date"] for row in self.store.history()], [monday, DAY])
        self.assertEqual(len(self.desktop.received), 1)
        self.assertIn(DAY, self.desktop.received[0][0])
        self.assertFalse(self.store.history()[0]["results"][0]["notify"])
