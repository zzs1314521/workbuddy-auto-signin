# workbuddy-auto-signin

用 GitHub Actions 每天自动完成 **WorkBuddy 国内版** 签到（+100 积分 / 天）。
签到逻辑来自 [agent-auto-signin](https://github.com/Hiwoniu/agent-auto-signin) 的 `signin.py`（MIT，见 `licenses/`）。

## 怎么工作

- `.github/workflows/workbuddy-signin.yml`：每天北京时间 09:30 领取，12:00 再补一次（已签返回 `ALREADY`，不会重复领），也可在 Actions 页面手动 `Run workflow`。
- `run_github.py`：读取 secret `WORKBUDDY_ACCOUNTS`，把每个账号写成临时登录态文件，逐个调用 `signin.py daily`。
- `signin.py`：真正去 WorkBuddy 接口查状态、签到。

## 配置（只需一次）

在仓库 **Settings → Secrets and variables → Actions → New repository secret** 新建：

- 名称：`WORKBUDDY_ACCOUNTS`
- 值：JSON 数组，每个账号一项，字段来自 WorkBuddy 登录态：

```json
[
  {
    "uid": "账号 uid",
    "nickname": "备注名",
    "access_token": "access token",
    "domain": "www.codebuddy.cn",
    "refresh_token": "refresh token",
    "expires_at": 1798861275
  }
]
```

只放 `realm` 为 `cn` 的账号；国际版（`www.workbuddy.ai`）脚本不代领（需要当天在客户端发起对话）。

## 注意

- **令牌会过期**：当前两个账号的 `access_token` 到 2027-01-02 11:41（北京时间）过期，到期后重新从 WorkBuddy 登录态导出 `access_token`，更新这个 secret 即可。脚本不做自动续期。
- **GitHub 会停用长期不活跃仓库的定时任务**：仓库 60 天没有任何提交/操作时，schedule 会被自动禁用，到 Actions 页面点一下 `Enable workflow` 或手动 Run 一次即可恢复。
- 定时任务在 GitHub 高负载时可能延迟几分钟到几十分钟，属正常。
- 仓库现在是 **Public**：GitHub 账号当前有账单/额度问题，私有仓库的 Actions 无法启动；公开仓库的 runner 免费且不限分钟，secret 仍加密保存、日志已脱敏，可放心公开。
- 失败时工作流会标红并给你发邮件，方便发现令牌过期等问题。

## 本地运行

```bash
export WORKBUDDY_ACCOUNTS='[{"uid":"...","access_token":"...","domain":"www.codebuddy.cn"}]'
python3 run_github.py
```
