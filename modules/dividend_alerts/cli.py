"""Scheduled checker and restricted JSON exchange for local clients."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys

from .api import request, scheduled_check


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="红利股收盘提醒")
    parser.add_argument("command", choices=("status", "run", "rpc"), default="status", nargs="?")
    parser.add_argument("action", nargs="?")
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            result = scheduled_check()
        elif args.command == "rpc":
            data = json.loads(sys.stdin.buffer.read(16385) or b"{}")
            result = request(args.action, data)
        else:
            result = request("status")
    except (OSError, sqlite3.Error, ValueError):
        result = {"ok": False, "status": 503, "message": "本机监控不可用，请检查配置"}
    if sys.stdout:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return int(args.command != "rpc" and (result.get("ok") is False or result.get("status") == "error"))


if __name__ == "__main__":
    raise SystemExit(main())
