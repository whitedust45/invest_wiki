# 个人投资账本与知识库

记录现金与持仓，阅读研究笔记，按自己设置的条件复查沪深红利股。项目供个人使用，不接入券商交易，也不会自动下单。

## 在 Windows 打开账本

安装 Python 3.11 或更高版本，并让 `python` 在命令行可用。双击 [打开投资账本.cmd](打开投资账本.cmd)，保留打开的服务窗口。也可以在项目根目录运行以下命令。

```powershell
python invest.py ledger --open --host 127.0.0.1
```

默认入口是 [本机账本](http://127.0.0.1:8775/)。同一地址会按设备选择[桌面布局](http://127.0.0.1:8775/apps/dashboard/index-desktop.html)或[手机布局](http://127.0.0.1:8775/apps/dashboard/index.html)。手机上的回环地址指向手机自身。本机默认只监听本机地址。仅在了解网络边界后才按[服务说明](services/sync/README.md)配置其他访问方式。

| 想做的事 | 从哪里进入 |
| --- | --- |
| 看资产、现金和最近流水 | 总览。点眼睛可以隐藏总览金额 |
| 录入资金或买卖 | 记一笔 → 现金池或对应策略 |
| 设置收盘条件 | 收盘提醒 → 添加股票，也可以从高分红进入 |
| 查研究笔记 | 知识库。用股票代码、名称、术语或多个关键词搜索，选择是否包含草稿 |
| 导出或恢复 | 更多操作 → 导出全部、导入备份。参数与备份可查看 SQLite 流水快照 |

## 收盘提醒

1. 选择候选股或输入沪深 A 股六位代码。新环境的规则清单为空。
2. 在 PE-TTM、PB 和未复权收盘价中至少填写一个上限或下限。价格按人民币元录入，最多两位小数。等于阈值也算命中。
3. 默认任一指标满足即可，按命中交易日汇总一次。可选全部满足或仅首次越线。先用「预览结果」试算，再保存。
4. 首次配置后台任务时，运行下方安装命令。已安装可直接查看状态。检查和推送不要求网页、数据库服务或微信小程序持续打开。

```powershell
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Install
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Status
```

北京时间 16:30 首查，行情延迟时重试，错过的交易日在下次登录或运行时补查。电脑关机或离线时无法准点推送。默认使用 Windows 桌面通知，可选微信 PushPlus 或 SMTP 邮件。见[监控规则、数据来源与手机通知](modules/dividend_alerts/README.md)。

## 两套账本的边界

- **本机网页**沿用原有个人账本和金额口径。浏览器本地存储保留主数据，SQLite 追加镜像只含流水与设置。清除浏览器前请导出完整 JSON。切换浏览器、域名或端口会切换本地存储空间。可选 Gitee 同步，未配置时也可本地使用。
- **微信小程序**使用 Java 21、Spring Boot、MyBatis 和 MySQL 管理独立的复式账本。按原币种最小单位保存金额，API 传十进制字符串。人民币和美元分开核算。更正使用冲正与替代分录。历史文件需经过受控导入，网页和小程序不会自动合并账务。
- **共用内容**包括整理后的 Wiki，以及同一 Windows 用户下的本机提醒清单与历史。提醒不读取持仓、不改动流水，也不从研究笔记生成默认阈值。规则与推送凭据不在账本导出和 Gitee 同步范围内。

网页支持高分红、QQQ/QLD、IC/IM 和深度虚值 Put 四个策略模块。微信小程序还提供股票与 ETF 的 FIFO 成本核算、期货与期权事实、利息和公司行为、估值、对账、审计导出与加密快照。本期保持原投资规则与个人记账口径。项目使用 Codex 与 GPT 系列模型辅助工程实现，投资规则、真实数据和发布决策由本人掌握。

## 项目入口

- [知识库目录](HOME.md) · [Wiki 索引](knowledge/wiki/index.md) · [维护规范](AGENTS.md)
- [本地账本与恢复](modules/ledger/README.md) · [公共行情接口](modules/market_data/README.md)
- [小程序与 Java 后端启动](new_project/README.md) · [API 契约](new_project/contracts/openapi/investment-api.yaml)
- [微信小程序与 Java 实施规划](docs/designs/wechat-miniprogram-java-ddd-implementation-plan.md) · [功能迁移矩阵](docs/designs/dashboard-miniprogram-feature-equivalence.md)
- [本次验证记录](openspec/changes/improve-personal-investment-workspace/verification.md) · [正式发布门禁](new_project/infra/RELEASE_GATE.md)

微信登录目前使用本地调试模式。正式上线还需完成真实登录、备案 HTTPS 域名、生产权限和加密、恶意文件扫描、数据源授权、隐私声明及真机回归。
