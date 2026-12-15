#!/usr/bin/env python3
"""把签到结果通过 PushPlus（推送加）以 HTML 卡片形式推送到微信。"""
import html
import json
import os
import re
import sys
import urllib.request

LINE_RE = re.compile(r"^\[(\d+)\]\s+(.*?):\s+(\{.*\})\s*$")

# 状态 -> (徽章文字, 文字色, 背景色)
STATUS = {
    "ALREADY": ("今日已签", "#15803d", "#dcfce7"),
    "CLAIMED": ("已领取", "#15803d", "#dcfce7"),
    "INACTIVE": ("活动未开启", "#57606a", "#eef1f4"),
    "DRY_RUN": ("未领取", "#1d4ed8", "#dbeafe"),
    "NO_AUTH": ("需重新登录", "#b91c1c", "#fee2e2"),
    "NO_SESSION": ("需重新登录", "#b91c1c", "#fee2e2"),
    "AUTH_REJECTED": ("认证被拒", "#b91c1c", "#fee2e2"),
    "FORBIDDEN": ("无权限", "#b91c1c", "#fee2e2"),
    "NETWORK": ("网络异常", "#b91c1c", "#fee2e2"),
    "TIMEOUT": ("超时", "#b91c1c", "#fee2e2"),
    "ERROR": ("脚本异常", "#b91c1c", "#fee2e2"),
    "UNKNOWN": ("状态未知", "#b45309", "#fef3c7"),
}

CARD = ("border:1px solid #e6e8ec;border-radius:14px;padding:16px 18px;"
        "margin-top:12px;background:#ffffff;")
METRIC = ("display:inline-block;width:31%;margin:0 1% 0 0;background:#f6f8fa;"
          "border-radius:10px;padding:10px 0;text-align:center;vertical-align:top;")
METRIC_NUM = "font-size:18px;font-weight:700;color:#1f2328;line-height:1.2;"
METRIC_LABEL = "font-size:11px;color:#8b949e;margin-top:2px;"


def _parse(lines):
    """把 runner 输出解析成 [{'name','data','raw'}] 列表。"""
    items = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        match = LINE_RE.match(line)
        if not match:
            continue
        name = re.sub(r"\s*\([^)]*\)\s*$", "", match.group(2)).strip()
        try:
            data = json.loads(match.group(3))
        except ValueError:
            data = {"result": "UNKNOWN", "report": match.group(3)[:200]}
        items.append({"name": name or "账号", "data": data})
    return items


def _badge(data):
    result = str(data.get("result") or "UNKNOWN")
    text, color, bg = STATUS.get(result, (result, "#57606a", "#eef1f4"))
    return (f'<span style="display:inline-block;padding:3px 12px;border-radius:999px;'
            f'background:{bg};color:{color};font-size:12px;font-weight:600;">'
            f'{html.escape(text)}</span>')


def _metric(value, label):
    return (f'<span style="{METRIC}"><div style="{METRIC_NUM}">{html.escape(str(value))}</div>'
            f'<div style="{METRIC_LABEL}">{html.escape(label)}</div></span>')


def _card(item):
    data = item["data"]
    report = str(data.get("report") or data.get("result") or "")
    growth = str(data.get("growth") or "").strip()
    parts = []
    if data.get("today_credit") is not None:
        parts.append(_metric("+" + str(data.get("today_credit")), "今日积分"))
    if data.get("streak_days") is not None:
        parts.append(_metric(str(data.get("streak_days")), "连续天数"))
    remaining = data.get("credits_remaining")
    parts.append(_metric(str(remaining) if remaining is not None else "—", "剩余积分"))
    metrics = "".join(parts)

    row = (
        f'<div style="{CARD}">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'<td style="font-size:16px;font-weight:600;color:#1f2328;">{html.escape(item["name"])}</td>'
        f'<td align="right">{_badge(data)}</td>'
        f'</tr></table>'
        f'<div style="font-size:13px;color:#57606a;margin-top:8px;line-height:1.6;">{html.escape(report)}</div>'
        + (f'<div style="font-size:12px;color:#57606a;margin-top:6px;line-height:1.5;">'
           f'🌱 成长中心：{html.escape(growth)}</div>' if growth else "")
        + (f'<div style="margin-top:10px;">{metrics}</div>' if metrics else "")
        + '</div>'
    )
    return row


def build_html(items, status, now_text):
    problems = [it for it in items if it["data"].get("needs_attention")]
    total = len(items)
    ok = total - len(problems)
    if problems or total == 0:
        headline = "签到需要处理 ⚠️"
        sub = f"{ok}/{total} 个账号正常"
        accent = "linear-gradient(135deg,#f59e0b,#ef4444)"
    else:
        headline = "今日签到完成 ✅"
        sub = f"{total}/{total} 个账号全部成功"
        accent = "linear-gradient(135deg,#4f7cff,#7b5cff)"

    cards = "".join(_card(it) for it in items) or (
        f'<div style="{CARD}font-size:13px;color:#57606a;">没有解析到签到结果</div>')

    return (
        '<div style="max-width:480px;margin:0 auto;padding:4px 2px;'
        'font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;color:#1f2328;">'
        f'<div style="background:{accent};border-radius:16px;padding:20px 22px;color:#ffffff;">'
        '<div style="font-size:12px;letter-spacing:2px;opacity:.85;">WORKBUDDY · 每日签到</div>'
        f'<div style="font-size:24px;font-weight:700;margin-top:8px;">{headline}</div>'
        f'<div style="font-size:12px;opacity:.85;margin-top:8px;">{html.escape(now_text)} · {html.escape(sub)}</div>'
        '</div>'
        + cards +
        '<div style="font-size:11px;color:#8b949e;text-align:center;margin-top:14px;">'
        '由 GitHub Actions 自动发送 · workbuddy-auto-signin</div>'
        '</div>'
    )


def _title(items):
    total = len(items)
    bad = sum(1 for it in items if it["data"].get("needs_attention"))
    if bad:
        return f"WorkBuddy 签到 ⚠️ {bad} 个需处理"
    if total == 0:
        return "WorkBuddy 签到 ⚠️ 无结果"
    return f"WorkBuddy 签到 ✅ {total}/{total}"


def main():
    token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not token:
        print("缺少 secret PUSHPLUS_TOKEN")
        return 1
    try:
        with open("signin-result.txt", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        lines = []
    items = _parse(lines)
    if items and all(str(it["data"].get("result")) == "ALREADY" and not it["data"].get("needs_attention")
                     for it in items):
        print("全部账号今日已签到（ALREADY），跳过推送")
        return 0
    now_text = os.environ.get("NOW_TEXT", "")
    content = build_html(items, os.environ.get("JOB_STATUS", ""), now_text)
    payload = {
        "token": token,
        "title": _title(items),
        "content": content,
        "template": "html",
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
            print("PushPlus:", body[:300])
            return 0 if '"code":200' in body.replace(" ", "") else 1
    except Exception as exc:  # noqa: BLE001
        print("PushPlus 发送失败：", type(exc).__name__, exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
