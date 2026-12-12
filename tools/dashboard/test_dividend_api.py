"""Local UI, CLI and Java bridge contract using an isolated profile."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


class AlertApiTests(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(
            patch.dict(os.environ, {"INVEST_ALERT_HOME": self.home, "ALERT_PUSHPLUS_TOKEN": "not-in-responses"})
        )
        self.rule = {"symbol": "000001", "limits": {"priceCent": {"high": "1299"}}}

    def cli(self, *args, payload=None):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "invest.py", "alerts", *args],
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            input=json.dumps(payload or {}),
        )
        self.assertEqual(result.returncode, 0, result.stderr[:200])
        self.assertNotIn("not-in-responses", result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_cli_status_and_private_bridge_share_rules_and_redact_keys(self):
        self.assertEqual(self.cli("run")["status"], "empty")
        saved = self.cli("rpc", "save", payload=self.rule)
        self.assertTrue(saved["ok"])
        (item,) = self.cli("status")["rules"]
        self.assertEqual(item["limits"], self.rule["limits"])
        self.assertIn("pushplus", saved["channels"])
        self.assertEqual(self.cli("rpc", "save", payload=self.rule)["status"], 409)
        self.assertEqual(self.cli("rpc", "remove", payload=item)["rules"], [])
        self.assertEqual(self.cli("rpc", "run")["status"], 400)

    def test_preview_is_non_mutating_uses_closed_session_and_never_sends(self):
        from datetime import datetime
        from modules.dividend_alerts.api import request

        with (
            patch("modules.market_data.close.CloseMarket.sessions", return_value=["2026-12-11"]) as dates,
            patch(
                "modules.market_data.close.CloseMarket.closes",
                return_value={
                    "2026-12-11": {
                        "symbol": "000001",
                        "priceCent": "1300",
                        "date": "2026-12-11",
                        "source": "测试",
                        "volume": "123",
                    }
                },
            ),
        ):
            result = request("preview", self.rule, now=datetime.fromisoformat("2026-12-14T13:30:00+08:00"))
        self.assertLess(dates.call_args.args[1], "2026-12-14")
        self.assertTrue(result["preview"]["hit"])
        self.assertFalse(result["preview"]["notify"])
        self.assertEqual(result["preview"]["date"], "2026-12-11")
        state = request("status")
        self.assertEqual((state["rules"], state["history"], state["lastRun"]), ([], [], None))

    def test_safe_replay_persists_across_processes_and_does_not_revive_deleted_rules(self):
        from modules.dividend_alerts.store import AlertStore

        request = {**self.rule, "_requestId": "local-edit-1"}
        first = self.cli("rpc", "save", payload=request)
        retry = self.cli("rpc", "save", payload=request)
        self.assertTrue(retry["ok"])
        self.assertEqual(first["rules"], retry["rules"])
        self.assertNotIn("local-edit-1", str(first))
        different = {**request, "name": "另一条请求"}
        self.assertEqual(self.cli("rpc", "save", payload=different)["status"], 409)
        deletion = {**first["rules"][0], "_requestId": "local-remove-1"}
        for _ in range(2):
            self.assertEqual(self.cli("rpc", "remove", payload=deletion)["rules"], [])
        self.assertEqual(self.cli("rpc", "save", payload=request)["rules"], [])
        with AlertStore().connection() as conn:
            self.assertEqual(
                [tuple(row) for row in conn.execute("SELECT action,symbol FROM rule_edits ORDER BY id")],
                [("save", "000001"), ("remove", "000001")],
            )

    def test_history_cursor_moves_back_only_and_limits_input(self):
        from modules.dividend_alerts.api import request
        from modules.dividend_alerts.store import AlertStore

        store = AlertStore()
        for day in ("2026-12-09", "2026-12-10", "2026-12-11"):
            self.assertTrue(store.record(day, [], {}, day))
        latest = request("status", {"limit": "2"})
        self.assertEqual([i["date"] for i in latest["history"]], ["2026-12-11", "2026-12-10"])
        self.assertEqual(latest["nextCursor"], "2026-12-10")
        older = request("status", {"limit": "2", "cursor": latest["nextCursor"]})
        self.assertEqual([i["date"] for i in older["history"]], ["2026-12-09"])
        self.assertIsNone(older["nextCursor"])
        for params in ({"cursor": "?"}, {"limit": "0"}, {"limit": "10000"}):
            self.assertEqual(request("status", params)["status"], 400)

    def test_personal_configuration_tolerates_windows_utf8_signature_and_never_leaks_tokens(self):
        from modules.dividend_alerts.api import request

        self.enterContext(
            patch.dict(os.environ, {"INVEST_ALERT_HOME": self.home, "LOCALAPPDATA": self.home}, clear=True)
        )
        (Path(self.home) / "notifications.env").write_text(
            "ALERT_PUSHPLUS_TOKEN=local-only\n", encoding="utf-8-sig"
        )
        result = request("status")
        self.assertEqual(result["channels"], ["desktop", "pushplus"])
        self.assertNotIn("local-only", str(result))

    def test_blank_example_never_activates_a_channel(self):
        from modules.dividend_alerts.api import request

        self.enterContext(
            patch.dict(os.environ, {"INVEST_ALERT_HOME": self.home, "LOCALAPPDATA": self.home}, clear=True)
        )
        template = ROOT / "modules/dividend_alerts/notifications.env.example"
        (Path(self.home) / "notifications.env").write_bytes(template.read_bytes())
        self.assertEqual(request("status")["channels"], ["desktop"])
