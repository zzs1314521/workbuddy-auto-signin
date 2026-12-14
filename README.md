# workbuddy-auto-signin

用 GitHub Actions 每天自动完成 **WorkBuddy** 的签到 + 成长中心任务，并把结果推送到微信（PushPlus）。
签到/成长中心逻辑来自 [agent-auto-signin](https://github.com/Hiwoniu/agent-auto-signin) 的 `signin.py`（MIT，见 `licenses/`），并对国际版做了兼容。

## 怎么工作

- `.github/workflows/workbuddy-signin.yml`：每天北京时间 09:30 跑一次，12:00 再补一次（幂等），也可在 Actions 页面手动 `Run workflow`。
- `run_github.py`：读取 secret `WORKBUDDY_ACCOUNTS`，逐个账号写入临时登录态文件，调用 `signin.py auto`。
- `signin.py auto`：签到 + 成长中心（旅行礼物、任务、补登卡、连登兑换、盲盒、Buddy）。
- `notify_pushplus.py`：把结果渲染成 HTML 卡片，通过 PushPlus 推到微信。

## 账号

- 国内版（`domain: www.codebuddy.cn`）：签到 + 成长中心全量。
- 国际版（`domain: www.workbuddy.ai`，可加 `"endpoint": "https://www.workbuddy.ai"`）：签到 + 连登兑换 + 补登卡；国际版没有旅行/抽奖模块，脚本会自动跳过。

## 配置（secret）

- `WORKBUDDY_ACCOUNTS`：JSON 数组，每个账号一项（`uid`、`nickname`、`access_token`、`domain`、`refresh_token`、`expires_at`；国际版再加 `endpoint`）。
- `PUSHPLUS_TOKEN`：PushPlus 推送加的 token（微信推送）。

## 注意

- **令牌会过期**：`access_token` 到期后重新导出并更新 `WORKBUDDY_ACCOUNTS`。脚本不做自动续期。
- **仓库为 Public**：账号有账单/额度问题导致私有仓库 Actions 无法启动；公开仓库 runner 免费，secret 仍加密、日志已脱敏。
- **60 天无提交活动** GitHub 会停用 schedule，到 Actions 页点 Enable workflow 即可恢复。
- 定时任务可能延迟几分钟到几十分钟，属正常。

## 本地运行

```bash
export WORKBUDDY_ACCOUNTS='[{"uid":"...","access_token":"...","domain":"www.codebuddy.cn"}]'
export PUSHPLUS_TOKEN='...'
python3 run_github.py
```
