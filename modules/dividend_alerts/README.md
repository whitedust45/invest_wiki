# 红利收盘提醒

在账本的「高分红 → 收盘提醒」里选择沪深 A 股或输入六位代码。候选来自 Wiki 高分红观察池和已有候选清单，只取名称与代码。所有阈值由本人填写。新安装时清单为空，用户保存并启用后才会检查。

## 规则与数据

- PE-TTM、PB 均为倍数，价格按人民币元输入，最多两位小数。系统把价格精确转换为正整数分。下限表示 ≤，上限表示 ≥。同一指标填了两端时，触及任一端即为该指标达标。
- 「任一」要求至少一项达标。「全部」要求每项都能确认达标。亏损、非正或缺失的估值不参与正向判断。成交量无效、日期或标的不符、收盘价冲突时跳过该股。数据不足时不凭空判为已恢复。
- 默认每个命中的交易日汇总一次。「仅首次越线」在首次确认达标时提醒，连续达标不重复，条件确认恢复后可再次触发。修改阈值视为新规则。只修改显示名称会保留越线状态及待补查日期。当天已生成最终汇总时，新增或修改的规则在下一次新交易日生效。试算只读取最近可用的收盘数据。
- 北京时间 16:30 后使用上证指数成交日线确认交易日。免费数据来自腾讯未复权日线与[东方财富个股估值](https://data.eastmoney.com/gzfx/list.html)，校验代码、交易日期、正成交量和收盘价。可在本机配置 `TUSHARE_TOKEN`，在对应数据缺失时尝试 [Tushare daily_basic](https://tushare.pro/document/2?doc_id=32)、daily 与 trade_cal。补单个估值指标时需确认同一股票、日期和收盘价，保留已有的有效数据及明确的亏损记录。免费源无需账户和密钥。外部接口可能延迟或调整，显示的来源和日期以实际返回为准。
- 16:30 首查，17:15、18:30、20:30、21:30 重试。数据不全时暂缓汇总，20:30 起可汇总已确认的命中项。全部暂不可用时保留待重试状态，跨日重启也会继续补查。出现可核验的后续交易日后，先前仍无记录的日期会标为未确认，避免堵住后续检查。明确的零成交、非正估值不会当作有效命中。错过的交易日按日期顺序补查。休市、停牌、未确认和失败原因可从页面查看。持续断网或关机无法准时提醒。
- 任务只负责监测，无券商连接。监控记录、规则、待发队列独立于账本、浏览器和 Gitee 同步。自动发送按日期及渠道去重。网络在第三方收到消息后中断时，外部渠道仍有重复投递的可能。发送状态表示本机或第三方通道接受了请求。

## Windows 本机

从仓库根目录执行。计划任务使用当前登录账户、当前 Python 的 pythonw.exe，无需打开浏览器或 Java 服务。更换仓库路径或 Python 环境后需从新目录再次安装。仅 Windows 桌面登录会话可显示桌面通知，勿扰模式和系统通知设置可能影响展示。

```powershell
python invest.py alerts status
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Plan
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Install
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Status
```

`python invest.py alerts run` 会执行到期检查并可能向已配置的渠道实际推送。只想验证阈值请用页面试算。若需停用整个定时任务，执行 `./tools/dashboard/install_dividend_alert_task.ps1 -Mode Remove`，个人设置和历史保留。

## 手机通知

本机个人目录默认为 `%LOCALAPPDATA%\InvestWiki\alerts`。规则和历史保存在 `alerts.sqlite3`。如需手机推送，在同一目录的 `notifications.env` 中填写以下任一组，每行一项，无引号，使用 UTF-8 保存。若文件尚不存在，可以复制[空白模板](notifications.env.example)并改名。密钥留在本机，不要提交或发给他人。修改后下一次任务读取生效。未配置时仅使用 Windows 桌面与页面记录。

- 微信可使用 [PushPlus](https://www.pushplus.plus/doc/guide/api.html) 的个人 token。填 `ALERT_PUSHPLUS_TOKEN`。该方式经过第三方，手机需完成该服务的接收绑定。
- 邮件使用 SMTP SSL。填写 `ALERT_SMTP_HOST`、`ALERT_SMTP_USER`、`ALERT_SMTP_PASSWORD`（授权码）、`ALERT_SMTP_TO`。端口 `ALERT_SMTP_PORT` 默认 465。
- 仅已配置的通道会收到命中的股票、触发值、阈值、交易日和来源，不发送持仓或流水。测试时可用环境变量 `INVEST_ALERT_HOME` 指向空目录隔离个人配置。

## 入口和运行边界

网页通过本机同源接口 `/api/dividend-alerts` 操作。微信小程序通过仅限 local 的管理员接口 `/api/v1/dividend-alerts` 访问同一 Windows 用户的清单。Java 从 `new_project/services/investment-api` 启动时默认向上三级定位仓库，可用 `INVEST_WORKSPACE` 和 `INVEST_PYTHON` 指定仓库根目录与 Python 解释器。小程序的其他功能无需本机监控组件。

只读查询使用 GET，save、remove、preview 使用 POST。编辑及删除要求原规则的 version，过期返回 409。页面为保存和删除生成请求键，重试沿用相同的键。成功写入与请求摘要在同一笔本地事务中记录，重复请求只返回最新状态。每页最多展示 30 个交易日，可查看更早记录。预览不会发送通知。个人配置文件不会通过 API、导出账本或静态目录暴露。
