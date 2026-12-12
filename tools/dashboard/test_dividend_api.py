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
        self.enterContext(patch.dict(os.environ, {"INVEST_ALERT_HOME": self.home,
                                               "ALERT_PUSHPLUS_TOKEN": "not-in-responses"}))
        self.rule = {"symbol": "000001", "limits": {"priceCent": {"high": "1299"}}}

    def cli(self, *args, payload=None):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", "invest.py", "alerts", *args],
                                cwd=ROOT, capture_output=True, encoding="utf-8", timeout=10,
                                input=json.dumps(payload or {}))
        self.assertEqual(result.returncode, 0, result.stderr[:200])
        self.assertNotIn("not-in-responses", result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_cli_status_and_private_bridge_share_rules_and_redact_keys(self):
        self.assertEqual(self.cli("run")["status"], "empty")
        saved = self.cli("rpc", "save", payload=self.rule)
        self.assertTrue(saved["ok"])
        item, = self.cli("status")["rules"]
        self.assertEqual(item["limits"], self.rule["limits"])
        self.assertIn("pushplus", saved["channels"])
        self.assertEqual(self.cli("rpc", "save", payload=self.rule)["status"], 409)
        self.assertEqual(self.cli("rpc", "remove", payload=item)["rules"], [])
        self.assertEqual(self.cli("rpc", "run")["status"], 400)
    def test_preview_is_non_mutating_uses_closed_session_and_never_sends(self):
        from datetime import datetime
        from modules.dividend_alerts.api import request
        with patch("modules.market_data.close.CloseMarket.sessions", return_value=["2026-12-11"]) as dates, \
                patch("modules.market_data.close.CloseMarket.closes", return_value={"2026-12-11": {
                    "symbol": "000001", "priceCent": "1300", "date": "2026-12-11",
                    "source": "测试", "volume": "123"}}):
            result = request("preview", self.rule, now=datetime.fromisoformat("2026-12-14T13:30:00+08:00"))
        self.assertLess(dates.call_args.args[1], "2026-12-14")
        self.assertTrue(result["preview"]["hit"])
        self.assertFalse(result["preview"]["notify"])
        self.assertEqual(result["preview"]["date"], "2026-12-11")
        state = request("status")
        self.assertEqual((state["rules"], state["history"], state["lastRun"]), ([], [], None))
