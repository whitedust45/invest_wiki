# 个人投资工作区验证记录

2026-12-13，北京时间。验证范围见[收盘提醒](specs/dividend-close-alerts/spec.md)和[个人账本](specs/personal-ledger/spec.md)。新旧账本保持独立，所有测试写入使用临时目录、模拟账户或一次性浏览器。没有用真实流水、持仓或通知对象做测试。

## 可复查的结果

| 项目 | 本次结果 |
| --- | --- |
| Python 3.12 | 账本及行情 163 项、本机服务 23 项，共 186 项通过。覆盖规则、定时、渠道、Wiki、同源访问、快照和原有策略工具。 |
| Java 21 | Maven 离线清理打包成功，161 项通过，零失败、零跳过。含带会话过滤器的 MockMvc 测试，调用真实本地 Python 进程和隔离数据库。 |
| 网页 | JavaScript 语法和核心计算测试通过。Chromium 在 320、390、768 和 1366 像素宽度验证总览、金额隐藏、记账、提醒、Wiki。另测导入损坏、配额耗尽、回滚和迟到响应。 |
| 布局和可访问性 | 在 320、390、768、1024 和 1280 像素宽度分别检查 41 个页面状态，未发现整页横向溢出或空白。每个宽度另选 15 个状态跑 axe 自动检查，所选 WCAG A/AA 规则未报违规。人工真机和辅助技术验收仍需单独进行。 |
| 微信小程序 | TypeScript 检查通过。微信开发者工具离线编译 9 个页面、底部导航和全局样式。页面测试用模拟微信接口验证输入、预览、撤销、重试与鉴权失败等行为。 |
| 契约和知识库 | OpenAPI 内部引用可解析，检索、详情、提醒状态、保存和错误样例符合对应 schema。索引 121 篇，默认检索 116 篇，5 篇草稿需显式选择。检查来源、关联、反向引用、翻页与拒绝读取原始素材。 |
| 本机启动 | 从日常使用目录运行 Windows 启动脚本，捕获打开浏览器的目标地址。两种设备跳转、10 个脚本及样式资源、矢量图、搜索与空规则接口正常。静态访问账本文件、Git 配置和原始素材被拒绝。 |
| 定时与通知 | Windows 当前用户低权限任务已安装，手动执行返回 0。确认北京时间 16:30 及 4 个重试时间、登录补查、错过任务后启动和禁止并行实例。使用系统适配器的只验证模式，未发送桌面弹窗、微信或邮件。真实环境为 0 条规则、0 份历史，只有桌面渠道。 |

### 行情核验

使用 2026-12-11 的公开日线及估值，与应用中的[指标口径和数据来源](../../../modules/dividend_alerts/README.md)一致。17 只候选股均取得同日 PE-TTM、PB、未复权收盘价和正成交量。对沪深各一只样本，在临时库人为构造可达条件，补查得到一条两股汇总，重开数据库再查未重复。没有把测试阈值写入个人设置。此结果只反映本次取数，无法保证每日准点返回。

### 复现主要检查

从项目根目录执行。小程序需先按锁文件安装开发依赖，后端需 Java 21 和 Maven。

```powershell
python -B -X utf8 -m unittest discover -s tools/dashboard -p "test_*.py"
python -B -X utf8 -m unittest discover -s services/sync
node --check apps/dashboard/app.js
node tools/dashboard/test_dashboard_core.mjs
npm --prefix new_project/apps/miniprogram run typecheck
node tools/dashboard/test_miniprogram.cjs
mvn -f new_project/services/investment-api/pom.xml clean package
openspec validate improve-personal-investment-workspace --strict
./tools/dashboard/install_dividend_alert_task.ps1 -Mode Status
```

Java 的本机桥接测试使用服务目录作为进程工作目录。只运行 Java 时，也可进入 `new_project/services/investment-api` 执行 `mvn clean package`。离线编译微信模板时将 `WX_COMPILER_DIR` 指向已安装开发者工具内的 `wcc-exec`。浏览器测试需要可解析的 `playwright-core` 和可用的 Chromium，`CHROME_PATH` 指向浏览器程序。提供 `axe-core` 并设置 `UI_A11Y=1` 后，运行 `node tools/dashboard/test_workspace_ui.mjs` 可附带可访问性检查。浏览器工具只用于验证，运行账本无需安装它们。

## 阶段和回归依据

| 本地分支 | 交付内容 |
| --- | --- |
| `codex/01-invest-foundation` | 从远端重建的主线按路径恢复原有项目，沿用主线价格历史。原始素材与原开发分支的 Git 树一致。解决 Windows 文件占用及依赖日期的测试问题，补本机数据保护。 |
| `codex/02-dividend-alerts` | 独立规则、行情、跨日状态、SQLite 持久化、按渠道投递、本地管理接口和 Windows 任务。 |
| `codex/03-dashboard-wiki` | 桌面、手机网页和微信小程序总览与导航，自选提醒管理、Wiki 搜索及双向关联。 |
| `codex/04-invest-verification` | 复核规范和需求，修复边界场景，补启动脚本、回归、操作与恢复说明。 |

对行为变更先写回归并观察失败，再实现和重跑。下面按评审时的提交范围 `28dd1a5..f0a2f6f` 保留原发现和处理结果。行号对应评审当时的代码。

## Standards

1. `modules/ledger/wiki.py:169–179` 只按状态排序，检索“120 日均线”首条为草稿。按 `knowledge/schema/frontmatter.md:104` 分开校验全量索引和默认召回，详情与反向引用采用相同可见范围。
2. `modules/ledger/wiki.py:16,56` 遗漏来源指标，小程序 `pages/wiki/wiki.wxml:36–38` 遗漏数据提供方。按来源规则补齐提供方、指标及日期，并测试 Yahoo Finance 来源。
3. `knowledge/wiki/index.md:13–15` 六个知识页内链使用文件路径。已按 `knowledge/schema/linking.md` 改回 Wiki 标识符链接，跨层文档保留相对路径。
4. `LocalWorkspaceController.java:40–42` 与小程序保存和删除未携带幂等键，丢失应答可能导致重试报冲突。两个客户端均使用请求键，事务内保存请求摘要和编辑记录，重复请求返回当前状态。
5. Java 实施规划要求统一契约和游标。原 `/api/v1/wiki` 缺契约，监控缺游标，错误缺追踪字段。已补齐 OpenAPI、翻页、错误码、追踪编号与详情。
6. `runner.py:115` 用“停牌”文案开头决定重试。已用 `retryable` 独立表示，改文案不影响调度。
7. 网页和小程序各自换算元与分。保留两个运行环境的适配，使用同一份 `tools/dashboard/alert_price_cases.json` 约束精度、前导零和无效输入。

规范评审共 7 项，最高为明确违规。5 项明确违规和 2 项判断项均已处理。

## Spec

1. **高**　隔日补查时，所有行情超时仍写入最终报告，导致恢复后漏查。现在保持末尾缺口可重试，后续交易日出现有效数据后可记录先前未确认的情况并继续。
2. **高**　缺失或非法成交量被当作零成交，延迟恢复时漏报。现在只有明确的零成交跳过重试，缺失或非法成交量等待核实。
3. **中**　仅修改股票名称会重置越线状态和生效日。现在只改名会保留状态与待补查日期。
4. **高**　小程序取消更正后，迟到的预览有机会将更正变为普通新增。现核对表单内容、更正目标及预览有效性，取消或更改后旧结果不能提交。

需求评审共 4 项，最高为高。3 项高、1 项中均已修复并回归。

## 最终补测与外部边界

- 手动补查与后台任务恰好重叠，两个进程拿到不同进度的行情时，曾出现连续越线重复报警。测试先复现两次发送，随后增加前一交易日报告校验。冲突时从已提交状态重新判断，验证只投递一次。
- 带 UTF-8 签名的 Windows 配置曾漏读首行访问密钥。统一解析后，有无签名均通过。接口报错但残留旧数据、日期异常和数值超出精度时均不采用相关字段。Tushare 补全缺项须核对同股同日同价。
- 本次未启动 Docker 基础设施，未做 MySQL、Redis、MinIO 全链路验证。未配置真实微信登录、真机、Tushare 凭据或手机接收渠道，相关适配通过隔离测试。未做生产部署、云同步写入或真实账务迁移。
- 电脑关机、未登录或离线时无法准点投递。重启后在登录或任务运行时补查。第三方接收成功但应答中断时仍可能重复投递。项目保留独立的投递记录，已确认成功的渠道不会自行重发。
- OpenSpec 变更保留在待用户验收状态，验收后再同步和归档。
