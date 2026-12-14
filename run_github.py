#!/usr/bin/env python3
"""GitHub Actions 多账号入口：把 WORKBUDDY_ACCOUNTS 里的每个账号逐个交给 signin.py。"""
import json
import os
import subprocess
import sys
import tempfile

SUMMARY_PATH = os.environ.get("SIGNIN_SUMMARY_PATH", "signin-result.txt")
_lines = []


def _log(line):
    print(line, flush=True)
    _lines.append(line)


def _write_summary():
    try:
        with open(SUMMARY_PATH, "w", encoding="utf-8") as handle:
            handle.write("\n".join(_lines) + "\n")
    except OSError:
        pass


def _accounts_from_env():
    raw = os.environ.get("WORKBUDDY_ACCOUNTS", "").strip()
    if not raw:
        raise SystemExit("缺少 secret WORKBUDDY_ACCOUNTS（JSON 数组）")
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("accounts", [data])
    if not isinstance(data, list):
        raise SystemExit("WORKBUDDY_ACCOUNTS 需要是 JSON 数组")
    return data



def _remaining_credits(session):
    """查询该账号当前剩余积分（get-user-resource 的 Accounts 余额求和）。"""
    try:
        import signin
        from datetime import datetime, timedelta
        headers = signin.build_headers(session)
        headers["Content-Type"] = "application/json"
        base = ("https://www.workbuddy.ai"
                if "workbuddy.ai" in session["auth"].get("domain", "")
                else "https://www.codebuddy.cn")
        now = datetime.now()
        fmt = lambda d: d.strftime("%Y-%m-%d %H:%M:%S")
        body = {
            "PageNumber": 1,
            "PageSize": 100,
            "ProductCode": "p_tcaca",
            "Status": [0, 3],
            "PackageEndTimeRangeBegin": fmt(now),
            "PackageEndTimeRangeEnd": fmt(now + timedelta(days=365 * 101)),
        }
        code, resp = signin.post(base + "/v2/billing/meter/get-user-resource", headers, body)
        if not (200 <= code < 300) or not isinstance(resp, dict):
            return None
        data = (((resp.get("data") or {}).get("Response") or {}).get("Data") or {})
        total = 0.0
        for account in data.get("Accounts") or []:
            def num(key):
                try:
                    return float(account.get(key) or 0)
                except (TypeError, ValueError):
                    return 0.0
            size = num("CycleCapacitySize")
            cycle_remain = num("CycleCapacityRemain")
            cycle_used = num("CycleCapacityUsed")
            cap_remain = num("CapacityRemain")
            if size > 0:
                remain = cycle_remain
            elif cycle_remain > 0 or cycle_used > 0:
                remain = cycle_remain
            else:
                remain = cap_remain
            total += max(remain, 0)
        return int(round(total))
    except Exception:
        return None

def _run_one(account, index):
    uid = str(account.get("uid") or "").strip()
    token = str(account.get("access_token") or account.get("accessToken") or "").strip()
    domain = str(account.get("domain") or "www.codebuddy.cn").strip()
    nickname = account.get("nickname") or ""
    if not uid or not token:
        _log(f"[{index}] 跳过：缺少 uid 或 access_token")
        return 1

    endpoint = str(account.get("endpoint") or "").strip()
    if not endpoint and "workbuddy.ai" in domain:
        endpoint = "https://www.workbuddy.ai"
    auth = {"accessToken": token, "domain": domain}
    if endpoint:
        auth["endpoint"] = endpoint
    session = {"auth": auth, "account": {"uid": uid}}
    fd, path = tempfile.mkstemp(prefix="workbuddy-auth-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(session, handle)
        env = dict(os.environ, WORKBUDDY_AUTH_FILE=path)
        proc = subprocess.run(
            [sys.executable, "signin.py", "auto"],
            env=env, capture_output=True, text=True, timeout=600,
        )
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

    lines = [line for line in (proc.stdout or "").splitlines() if line.strip()]
    payload = lines[-1] if lines else ""
    parsed = None
    if payload:
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = None
    remaining = _remaining_credits(session)
    if isinstance(parsed, dict) and remaining is not None:
        parsed["credits_remaining"] = remaining
        payload = json.dumps(parsed, ensure_ascii=False)
    label = f"{nickname} ({uid[:8]}…)" if nickname else f"{uid[:8]}…"
    _log(f"[{index}] {label}: {payload or '（无输出）'}")
    if proc.stderr and proc.stderr.strip():
        _log(f"[{index}] stderr: {proc.stderr.strip()[:500]}")
    return proc.returncode


def main():
    accounts = _accounts_from_env()
    if not accounts:
        raise SystemExit("WORKBUDDY_ACCOUNTS 是空数组")
    failures = 0
    for index, account in enumerate(accounts, 1):
        try:
            code = _run_one(account, index)
        except subprocess.TimeoutExpired:
            _log(f"[{index}] 超时")
            code = 1
        except Exception as exc:  # noqa: BLE001
            _log(f"[{index}] 异常：{type(exc).__name__}")
            code = 1
        if code != 0:
            failures += 1
    _log(f"完成：{len(accounts)} 个账号，{failures} 个需要处理")
    _write_summary()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
