"""Disposable HTTP fixture for browser regression tests with no network or real ledger."""

import os
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from modules.dividend_alerts import api
from modules.ledger import local_service as ledger


class FixtureHandler(ledger.SyncHandler):
    config = ledger.SyncConfig("", "", "", "", "", "", "127.0.0.1", 0)

    def log_message(self, *args):
        pass

    def handle_ic_im_valuation(self):
        self.send_json(200, ledger.read_json_file(ledger.VALUATION_JSON, {}))

    def handle_position_quotes(self):
        self.send_json(200, ledger.read_json_file(ledger.POSITION_QUOTES_JSON, {}))

    def handle_position_history(self):
        self.send_json(200, ledger.read_json_file(ledger.POSITION_HISTORY_JSON, {}))

    def handle_market_data_refresh_wiki(self):
        self.send_json(503, {"ok": False, "error": "offline fixture"})

    def handle_alert_request(self, action):
        if action == "preview":
            data = self.read_json_body()
            self.send_json(
                200,
                {
                    "ok": True,
                    "preview": {
                        "date": "2026-12-11",
                        "symbol": data["symbol"],
                        "hit": True,
                        "notify": False,
                        "matched": ["pe"],
                        "reason": "",
                        "quote": {"source": "隔离样本", "priceCent": "1200", "pe": "7.3", "pb": "0.8"},
                    },
                },
            )
            return
        super().handle_alert_request(action)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        os.environ["INVEST_ALERT_HOME"] = temp
        ledger.LEDGER_DB = Path(temp) / "fixture.db"
        api.configuration = lambda: {}
        with ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler) as httpd:
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            print(httpd.server_port, flush=True)
            sys.stdin.read()
            httpd.shutdown()
