"""Notification boundary tests. Never contact real recipients."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from modules.dividend_alerts.delivery import channels


class DeliveryTests(unittest.TestCase):
    def test_default_windows_message_keeps_user_text_out_of_the_command(self):
        self.assertEqual(list(channels({})), ["desktop"])
        with patch("subprocess.run") as windows:
            channels({})["desktop"]("收盘 · 提醒", "中文 & <公司> $name")
        args = windows.call_args
        self.assertNotIn("中文", str(args.args))
        self.assertEqual(json.loads(args.kwargs["input"].decode("utf-8"))["body"], "中文 & <公司> $name")
        self.assertTrue(args.kwargs["check"])
        self.assertTrue(args.kwargs["timeout"])

    def test_pushplus_ack_is_checked_and_token_is_only_sent_in_https_body(self):
        send = channels({"ALERT_PUSHPLUS_TOKEN": "private-value"})["pushplus"]
        with patch("urllib.request.urlopen") as request:
            response = request.return_value.__enter__.return_value
            response.read.return_value = b'{"code":200}'
            send("收盘提醒", "条件")
            req = request.call_args.args[0]
            self.assertEqual(req.full_url, "https://www.pushplus.plus/send")
            self.assertEqual(json.loads(req.data)["token"], "private-value")
            self.assertEqual(json.loads(req.data)["template"], "txt")
            response.read.return_value = b'{"code":403}'
            with self.assertRaises(RuntimeError):
                send("收盘提醒", "条件")

    def test_email_delivery_requires_explicit_private_settings_and_ssl(self):
        config = {
            "ALERT_SMTP_HOST": "mail.invalid",
            "ALERT_SMTP_USER": "me@example.invalid",
            "ALERT_SMTP_PASSWORD": "private-password",
            "ALERT_SMTP_TO": "phone@example.invalid",
        }
        self.assertNotIn("email", channels({"ALERT_SMTP_HOST": "mail.invalid"}))
        with patch("smtplib.SMTP_SSL") as client:
            channels(config)["email"]("红利收盘", "测试数据")
        self.assertEqual(client.call_args.args, ("mail.invalid", 465))
        self.assertTrue(client.call_args.kwargs["context"].check_hostname)
        message = client.return_value.__enter__.return_value.send_message.call_args.args[0]
        self.assertEqual(message["To"], "phone@example.invalid")
        self.assertNotIn("private-password", message.as_string())

    @unittest.skipUnless(sys.platform == "win32", "requires a Windows desktop")
    def test_windows_has_a_usable_delivery_adapter_without_showing_a_popup(self):
        import subprocess

        script = Path(__file__).resolve().parents[2] / "modules/dividend_alerts/notify.ps1"
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(script),
                "-ValidateOnly",
            ],
            timeout=12,
            check=True,
            input=json.dumps({"title": "测试", "body": "<内容> &"}).encode(),
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.assertIn(completed.stdout.strip(), (b"toast", b"tray"))

    @unittest.skipUnless(sys.platform == "win32", "validates the native Windows task")
    def test_installer_plan_is_non_mutating_hidden_and_catches_missed_checks(self):
        import subprocess

        root = Path(__file__).resolve().parents[2]
        script = root / "tools/dashboard/install_dividend_alert_task.ps1"
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(script),
                "-Mode",
                "Plan",
                "-Python",
                sys.executable,
            ],
            timeout=25,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace")[:200])
        task = json.loads(result.stdout.decode("utf-8-sig"))
        self.assertEqual(task["name"], "InvestWiki-DividendClose")
        self.assertEqual(Path(task["root"]), root)
        self.assertEqual(task["times"][0], "16:30")
        self.assertTrue(task["times"][-1] >= "20:30")
        self.assertTrue(task["onLogin"] and task["startWhenAvailable"])
        self.assertIn("modules.dividend_alerts.cli run", task["arguments"])
        self.assertEqual(Path(task["executable"]).name, "pythonw.exe")
        self.assertEqual(task["multipleInstances"], "IgnoreNew")
