#!/usr/bin/env python3
"""把签到结果通过 PushPlus（推送加）推送到微信。"""
import json
import os
import sys
import urllib.request


def main():
    token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not token:
        print("缺少 secret PUSHPLUS_TOKEN")
        return 1
    try:
        with open("signin-result.txt", encoding="utf-8") as handle:
            content = handle.read().strip()
    except OSError:
        content = ""
    status = os.environ.get("JOB_STATUS", "unknown")
    title = "WorkBuddy 签到结果（%s）" % ("成功" if status == "success" else "需处理")
    payload = {
        "token": token,
        "title": title,
        "content": content or "（无结果）",
        "template": "txt",
    }
    req = urllib.request.Request(
        "https://www.pushplus.plus/send",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace")
            print("PushPlus:", body[:500])
            return 0 if '"code":200' in body.replace(" ", "") else 1
    except Exception as exc:  # noqa: BLE001
        print("PushPlus 发送失败：", type(exc).__name__, exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
