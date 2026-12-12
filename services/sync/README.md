# 本地服务与可选 Gitee 同步

`services/sync` 保留兼容入口。实际服务在 [local_service.py](../../modules/ledger/local_service.py)，同时提供网页、账本快照、行情、知识库和提醒管理。浏览器账本以本机数据为主，SQLite 保留流水和设置的历史镜像。Gitee 只用于已配置的私人 JSON 同步，服务端读取 Gitee token，网页不接触它。监控数据库与手机推送凭据不参与同步。

本地模式默认监听 127.0.0.1。无需 Gitee 凭据即可使用本地网页与 SQLite 备份。可选的云同步配置从 `services/sync/.env` 读取，字段示例见 `.env.example`。健康检查的 `sync_enabled` 会标明是否具备连接 Gitee 的配置。

服务只提供明确列出的页面、脚本、样式与公开行情文件。配置密钥后，除健康检查外的 API 均要求 `X-App-Key` 或 Bearer 认证。请从同一地址访问页面和 API，跨站请求会被拒绝。向局域网开放监听前必须先配置 APP_ACCESS_KEY，保持服务仅供本人使用。

## 本地运行

在项目根目录运行以下命令。

```bash
python3 modules/ledger/local_service.py
```

默认本机地址可直接进入桌面或手机布局。

```text
http://127.0.0.1:8775/apps/dashboard/index.html
http://127.0.0.1:8775/apps/dashboard/index-desktop.html
```

首次使用云同步前，可在确认目标私库后显式写入或刷新基础 JSON。

```bash
python3 modules/ledger/local_service.py --init-gitee
```

以下接口提供状态查询和同步。

```text
GET  /api/sync/health
GET  /api/sync/status
GET  /api/sync/data
GET  /api/sync/data/{domain}
POST /api/sync/data/{domain}
```

只有显式配置密钥后才可读写云端数据。云端数据接口使用以下请求头。

```text
X-App-Key: <APP_ACCESS_KEY>
```

## Gitee 数据文件

`--init-gitee` 会在配置的 Gitee 私库中维护以下 JSON 文件。

```text
ledger/current.json
dashboard/state.json
valuation/ic-im.json
positions/quotes.json
positions/history.json
meta/sync-meta.json
```

`dashboard/state.json` 是前端多端一致性的完整状态文件，包含 `ledger`、`positionValuations`、`history`、`valuation` 和 `historyView`。

## 前端自动同步策略

- 本地保存成功后，前端会 debounce 后自动推送 `dashboard/state.json`
- 自动推送前会先读取 Gitee 远端
- 如果远端与上次确认的同步基线一致，才允许自动覆盖远端
- 如果远端也发生变化，自动推送暂停，前端显示冲突选择面板
- 拉取远端覆盖本地时不会立刻反向自动推送
