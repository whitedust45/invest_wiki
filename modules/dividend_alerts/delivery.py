"""Delivery adapters only. Never store a credential or return one to the UI."""

from __future__ import annotations

import json
import os
import smtplib
import ssl
import subprocess
import urllib.request
from email.message import EmailMessage
from functools import partial
from pathlib import Path


def desktop(title: str, body: str) -> None:
    powershell = (
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    command = [
        str(powershell),
        "-NoProfile",
        "-NonInteractive",
        "-WindowStyle",
        "Hidden",
        "-File",
        str(Path(__file__).with_name("notify.ps1")),
    ]
    subprocess.run(
        command,
        input=json.dumps({"title": title, "body": body}, ensure_ascii=False).encode(),
        check=True,
        capture_output=True,
        timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def pushplus(token: str, title: str, body: str) -> None:
    payload = {"token": token, "title": title, "content": body, "template": "txt", "channel": "wechat"}
    request = urllib.request.Request(
        "https://www.pushplus.plus/send",
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        if json.loads(response.read(16384)).get("code") != 200:
            raise RuntimeError("PushPlus 未接受提醒")


def email(config: dict, title: str, body: str) -> None:
    message = EmailMessage()
    message["Subject"] = title
    message["From"] = config["ALERT_SMTP_USER"]
    message["To"] = config["ALERT_SMTP_TO"]
    message.set_content(body)
    port = int(config.get("ALERT_SMTP_PORT") or "465")
    with smtplib.SMTP_SSL(
        config["ALERT_SMTP_HOST"], port, timeout=15, context=ssl.create_default_context()
    ) as client:
        client.login(config["ALERT_SMTP_USER"], config["ALERT_SMTP_PASSWORD"])
        client.send_message(message)


def channels(config: dict) -> dict:
    result = {"desktop": desktop}
    if token := config.get("ALERT_PUSHPLUS_TOKEN"):
        result["pushplus"] = partial(pushplus, token)
    if all(config.get(f"ALERT_SMTP_{key}") for key in ("HOST", "USER", "PASSWORD", "TO")):
        result["email"] = partial(email, config)
    return result
