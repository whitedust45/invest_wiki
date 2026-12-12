"""HTTP contract of the local, single-user ledger. Real accounts are never used."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from modules.ledger import local_service as ledger


class LocalLedgerTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(ledger, "LEDGER_DB", root / "ledger.db"))
        self.enterContext(patch.object(ledger, "read_env", return_value={}))
        self.enterContext(patch.object(ledger, "refresh_wiki_market_data", return_value={}))

        class Handler(ledger.SyncHandler):
            def log_message(self, *args):
                pass

        self.handler = Handler
        Handler.config = ledger.SyncConfig.load()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, path, method="GET", body=None, **headers):
        connection = HTTPConnection(*self.server.server_address, timeout=4)
        self.addCleanup(connection.close)
        content = None if body is None else json.dumps(body)
        if content is not None:
            headers.setdefault("Content-Type", "application/json")
        connection.request(method, path, body=content, headers=headers)
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()

    def test_offline_local_mode_keeps_backups_and_explicitly_disables_cloud(self):
        self.assertEqual(self.handler.config.host, "127.0.0.1")
        status, _, data = self.request("/api/sync/health")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(data)["sync_enabled"])
        self.assertEqual(self.request("/api/sync/status")[0], 503)
        self.assertEqual(self.request("/api/sync/data/dashboardState", "POST", {})[0], 503)
        sample = {"entries": [{"id": "test", "amountCents": 123}], "settings": {"currency": "CNY"}}
        self.assertEqual(self.request("/api/ledger", "POST", sample)[0], 200)
        result = json.loads(self.request("/api/ledger")[2])
        self.assertEqual(result["snapshot"]["ledger"], sample)
        self.assertEqual(len(json.loads(self.request("/api/ledger/backups")[2])["backups"]), 1)

    def test_public_static_files_exclude_project_sources_and_all_private_state(self):
        for path in (
            "/apps/dashboard/index-desktop.html",
            "/apps/dashboard/index.html",
            "/apps/dashboard/app.js",
            "/apps/dashboard/ledger-storage.js",
            "/apps/dashboard/data/position-quotes.json",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 200)
        for path in (
            "/AGENTS.md",
            "/.git/config",
            "/services/sync/.env",
            "/knowledge/raw/",
            "/apps/dashboard/data/README.md",
            "/apps/dashboard/data/ledger.db",
            "/apps/dashboard/../..%2fAGENTS.md",
            "/apps/dashboard/config/sync.local.json",
        ):
            for method in ("GET", "HEAD"):
                with self.subTest(path=path, method=method):
                    self.assertEqual(self.request(path, method)[0], 404)
        self.assertEqual(self.request("/")[0], 302)

    def test_cross_origin_or_unauthenticated_requests_cannot_read_or_change_snapshots(self):
        url = "/api/ledger"
        status, headers, _ = self.request(url)
        self.assertEqual(status, 200)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        for header in (
            {"Origin": "https://example.invalid"},
            {"Origin": "null"},
            {"Host": "example.invalid"},
            {"Sec-Fetch-Site": "cross-site"},
        ):
            self.assertEqual(self.request(url, "POST", {"entries": []}, **header)[0], 403)
        self.assertTrue(json.loads(self.request(url)[2])["empty"])
        self.handler.config = ledger.SyncConfig("", "", "", "", "", "local-key", "127.0.0.1", 8775)
        for path in [url, url + "/backups", "/api/market-data/watchlist"]:
            self.assertEqual(self.request(path)[0], 401)
        auth = {"X-App-Key": "local-key", "Origin": f"http://127.0.0.1:{self.server.server_port}"}
        self.assertEqual(self.request(url, "POST", {"entries": [], "settings": {}}, **auth)[0], 200)
        self.assertFalse(json.loads(self.request(url, **auth)[2])["empty"])

    def test_invalid_mirror_cannot_shadow_the_last_good_backup(self):
        sample = {"entries": [{"id": "kept"}], "settings": {}}
        self.assertEqual(self.request("/api/ledger", "POST", sample)[0], 200)
        for body in ({}, {"entries": None}, {"entries": [None]}, {"entries": [], "settings": []}):
            with self.subTest(body=body):
                self.assertEqual(self.request("/api/ledger", "POST", body)[0], 400)
        self.assertEqual(json.loads(self.request("/api/ledger")[2])["snapshot"]["ledger"], sample)

    def test_only_valid_market_symbols_can_be_forwarded_to_quote_tools(self):
        for path in (
            "/api/position-quotes?symbol=-invalid",
            "/api/position-history?symbol=bad%20name",
            "/api/position-history?symbol=600036&end_date=not-a-date",
            "/api/market-data/refresh-wiki?end_date=2026-02-30",
        ):
            with self.subTest(path=path):
                method = "POST" if "refresh-wiki" in path else "GET"
                with patch.object(
                    ledger.subprocess, "run", return_value=ledger.subprocess.CompletedProcess([], 0)
                ):
                    self.assertEqual(self.request(path, method)[0], 400)

    def test_dividend_api_is_local_key_protected_and_disjoint_from_ledger(self):
        import os

        home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"INVEST_ALERT_HOME": home}))
        root = "/api/dividend-alerts"
        item = {"symbol": "600036", "limits": {"pe": {"low": "8"}}}
        self.handler.config = ledger.SyncConfig("", "", "", "", "", "key", "127.0.0.1", 8775)
        self.assertEqual(self.request(root)[0], 401)
        headers = {"X-App-Key": "key"}
        self.assertEqual(self.request(root, **headers)[0], 200)
        self.assertEqual(self.request(root + "/save", "POST", {}, **headers)[0], 400)
        status, _, data = self.request(root + "/save", "POST", item, **headers)
        self.assertEqual(status, 200)
        (rule,) = json.loads(data)["rules"]
        self.assertEqual(rule["symbol"], "600036")
        self.assertEqual(self.request(root + "/save", "POST", item, **headers)[0], 409)
        self.assertEqual(self.request(root + "/run", "POST", {}, **headers)[0], 404)
        self.assertEqual(self.request(root + "/remove", "POST", rule, **headers)[0], 200)
        self.assertEqual(json.loads(self.request(root, **headers)[2])["rules"], [])
        self.assertTrue(json.loads(self.request("/api/ledger", **headers)[2])["empty"])

    def test_wiki_is_read_only_id_based_and_same_origin(self):
        status, headers, data = self.request("/api/wiki?q=600036&kind=entity")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(json.loads(data)["items"][0]["id"], "china-merchants-bank")
        self.assertIn("body", json.loads(self.request("/api/wiki?id=moat")[2])["page"])
        self.assertEqual(self.request("/api/wiki?id=..%2Fraw%2Fdemo")[0], 400)
        self.assertEqual(self.request("/api/wiki?id=log")[0], 404)
        self.assertEqual(self.request("/api/wiki?id=moat&file=overview")[0], 400)
        self.assertEqual(self.request("/api/wiki", Origin="https://elsewhere.test")[0], 403)
        self.assertNotEqual(self.request("/api/wiki", "POST", {})[0], 200)
        self.assertEqual(self.request("/knowledge/wiki/overview.md")[0], 404)

    def test_wiki_drafts_are_explicit_and_pagination_is_validated(self):
        path = "/api/wiki?id=qld-qqq-120ma-tactical-strategy"
        self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(json.loads(self.request(path + "&drafts=1")[2])["page"]["status"], "draft")
        self.assertEqual(self.request(path + "&drafts=off")[0], 400)
        first = json.loads(self.request("/api/wiki?limit=2")[2])
        self.assertEqual(len(first["items"]), 2)
        second = json.loads(self.request("/api/wiki?limit=2&cursor=" + first["nextCursor"])[2])
        self.assertNotEqual(first["items"][0], second["items"][0])
        self.assertEqual(self.request("/api/wiki?limit=1000000")[0], 400)

    def test_rule_writes_replay_only_the_same_request_and_do_not_expose_key(self):
        import os

        home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"INVEST_ALERT_HOME": home}))
        root = "/api/dividend-alerts"
        item = {"symbol": "600036", "limits": {"pe": {"low": "8"}}}
        headers = {"Idempotency-Key": "profile-001"}
        for _ in range(2):
            status, _, data = self.request(root + "/save", "POST", item, **headers)
            self.assertEqual(status, 200)
            self.assertNotIn(b"profile-001", data)
        self.assertEqual(self.request(root + "/save", "POST", {**item, "enabled": False}, **headers)[0], 409)
        self.assertEqual(self.request(root + "?limit=0")[0], 400)
        self.assertIsNone(json.loads(self.request(root + "?limit=1")[2])["nextCursor"])

    def test_optional_launcher_opens_desktop_only_after_binding_and_uses_loopback(self):
        with patch.object(ledger, "ThreadingHTTPServer") as http, patch("webbrowser.open") as browser:
            http.return_value.server_port = 8775
            self.assertEqual(ledger.main(["--open", "--host", "127.0.0.1", "--port", "8775"]), 0)
            browser.assert_called_once_with("http://127.0.0.1:8775/")
            http.return_value.serve_forever.assert_called_once()
            http.return_value.server_close.assert_called_once()
            browser.reset_mock()
            self.assertEqual(ledger.main([]), 0)
            browser.assert_not_called()

    def test_launcher_reuses_verified_local_service_only(self):
        import errno

        port = self.server.server_address[1]
        args = ["--open", "--host", "127.0.0.1", "--port", str(port)]
        with (
            patch.object(ledger, "ThreadingHTTPServer", side_effect=OSError(errno.EADDRINUSE, "busy")),
            patch("webbrowser.open") as browser,
        ):
            self.assertEqual(ledger.main(args), 0)
            browser.assert_called_once_with(f"http://127.0.0.1:{port}/")
            browser.reset_mock()
            with patch.object(
                self.handler,
                "handle_sync_health",
                lambda service: service.send_json(200, {"service": "different"}),
            ):
                with self.assertRaises(SystemExit):
                    ledger.main(args)
            browser.assert_not_called()

    def test_live_price_is_same_origin_filtered_json_without_third_party_scripts(self):
        headers = self.request("/apps/dashboard/index-desktop.html")[1]
        self.assertIn("script-src 'self';", headers.get("Content-Security-Policy", ""))
        path = "/api/market-data/quote?symbol="
        quote = {
            "symbol": "600036",
            "price": 33.25,
            "source": "腾讯A股",
            "trade_time": "20261211150100",
            "fallback_reason": "private details",
            "extra": "private",
        }
        with patch(
            "modules.market_data.providers.FreeMarketDataProvider.fetch_quote", return_value=quote
        ) as fetch:
            for invalid in ("", "AAPL", "invalid", "600036&symbol=600000"):
                self.assertEqual(self.request(path + invalid)[0], 400)
            self.assertEqual(self.request(path + "600036", Origin="https://different.test")[0], 403)
            fetch.assert_not_called()
            status, _, data = self.request(path + "600036")
            self.assertEqual(status, 200)
            self.assertNotIn(b"private", data)
            self.assertEqual(
                json.loads(data)["quote"],
                {
                    "symbol": "600036",
                    "price": "33.25",
                    "currency": "CNY",
                    "source": "腾讯A股",
                    "trade_time": "20261211150100",
                },
            )
            fetch.assert_called_once_with("600036")
            for invalid in ({"price": float("nan")}, {"price": -1}, {"symbol": "000001"}, {"trade_time": ""}):
                fetch.return_value = {**quote, **invalid}
                self.assertEqual(self.request(path + "600036")[0], 503)
            fetch.side_effect = TimeoutError("secret")
            status, _, data = self.request(path + "600036")
            self.assertEqual(status, 503)
            self.assertNotIn(b"secret", data)

    def test_navigation_cancelling_a_response_is_harmless_but_other_io_failures_surface(self):
        from unittest.mock import Mock

        client = Mock()
        for error in (BrokenPipeError(), ConnectionResetError(), ConnectionAbortedError()):
            client.wfile.write.side_effect = error
            ledger.SyncHandler.send_json(client, 200, {"ok": True})
            self.assertTrue(client.close_connection)
        client.wfile.write.side_effect = OSError("unexpected")
        with self.assertRaises(OSError):
            ledger.SyncHandler.send_json(client, 200, {"ok": True})

    def test_infinite_quantities_cannot_damage_the_latest_snapshot(self):
        snapshot = {"entries": [{"amount": 1}], "settings": {}}
        self.assertEqual(self.request("/api/ledger", "POST", snapshot)[0], 200)
        for bad in (float("inf"), float("-inf"), float("nan")):
            self.assertEqual(self.request("/api/ledger", "POST", {"entries": [{"amount": bad}]})[0], 400)
        self.assertEqual(json.loads(self.request("/api/ledger")[2])["snapshot"]["ledger"], snapshot)


class WindowsConfigurationTests(unittest.TestCase):
    def test_access_key_on_the_first_line_of_a_bom_file_is_retained(self):
        with tempfile.TemporaryDirectory() as root:
            settings = Path(root) / ".env"
            for encoding in ("utf-8-sig", "utf-8"):
                with self.subTest(encoding=encoding):
                    settings.write_text("APP_ACCESS_KEY=local-test\n# no server\n", encoding=encoding)
                    self.assertEqual(ledger.read_env(settings), {"APP_ACCESS_KEY": "local-test"})
