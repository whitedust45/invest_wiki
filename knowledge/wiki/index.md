---
description: Wiki 内容索引，按类别组织所有页面
updated: 2026-12-13
---

# Wiki 索引

> 本文件是结构性索引，不遵循 wiki 页面的完整 frontmatter 规范。
> Agent 查询时先读本文件定位候选页面，再深入阅读具体页面。

## 常用入口

- 从 [全局概览](overview.md) 进入投资框架，或查阅 [术语表](../schema/glossary.md) 中的中英文同义词。
- **高分红** · [现金流观察候选池](portfolios/high-dividend-cashflow-watchlist.md) · [公司清单](portfolios/a-share-good-companies-list.md) · [护城河评估模板](portfolios/moat-evaluation-template.md)
- **仓位复核** · [仓位管理框架](portfolios/personal-position-sizing-framework.md) · [组合矩阵](portfolios/personal-hybrid-barbell-matrix.md)
- **收盘提醒** · [本机使用说明](../../modules/dividend_alerts/README.md)。历史研究中的价格与估值只对应原文日期。提醒条件由本人另行设置。

运行 `python invest.py ledger` 后打开账本的「知识库」，可用股票代码、名称或多个关键词检索正文，在相关页面和反向引用之间跳转。也可以直接用下方索引查找文件。

## 概览

| id | 标题 | summary |
|----|------|---------|
| overview | 投资理念全局概览 | 个人投资理念体系的全局概览，涵盖核心原则、方法论框架和演进记录 |

## 实体（Entities）

_公司、基金、投资人物_

| id | 标题 | domain | summary |
|----|------|--------|---------|
| berkshire-hathaway | 伯克希尔·哈撒韦 / Berkshire Hathaway | company | 依靠保险浮存金与高质量资本配置持续放大复利的多元控股集团 |
| c-d-inc | 建发股份 / C&D Inc. | company | 建发股份具备供应链龙头基础，但地产和美凯龙减值显著破坏了本轮样本中的质量与清晰度 |
| charlie-munger | 查理·芒格 / Charlie Munger | company | 芒格是巴菲特最关键的思想合伙人，推动伯克希尔从买便宜资产转向合理价买优秀企业 |
| china-merchants-bank | 招商银行 / China Merchants Bank | company | 招商银行是兼具零售护城河、优质资产质量、稳定ROE与高股息的高质量低估值银行样本 |
| china-ping-an | 中国平安 / China Ping An | company | 中国平安是兼具综合金融协同、寿险改革弹性与低估值高股息特征的综合金融龙头 |
| china-state-construction | 中国建筑 / China State Construction | company | 中国建筑是低估值高确定性的建筑央企样本，核心支撑来自资质壁垒、订单储备与持续分红 |
| fusen-home | 富森美 / Fusen Home | company | 富森美是区域垄断型高股息商业地产样本，其吸引力来自稳定租金现金流与潜在资产价值重估 |
| jiangsu-guotai | 江苏国泰 / Jiangsu Guotai | company | 江苏国泰是供应链稳健现金流与新能源弹性并存的低估值稳健型公司样本 |
| luzhou-laojiao | 泸州老窖 / Luzhou Laojiao | company | 泸州老窖是本轮样本里少见同时满足高ROE、高毛利、合理估值与高分红的高质量白酒标的 |
| meihua-biotech | 梅花生物 / Meihua Biotech | company | 梅花生物是本轮样本里少见兼具制造业高ROE、成本护城河、合理估值与高股息的全球龙头公司 |
| warren-buffett | 沃伦·巴菲特 / Warren Buffett | company | 以资本配置、长期再投资与坦诚沟通为核心风格的伯克希尔掌舵者 |
| wuliangye | 五粮液 / Wuliangye | company | 五粮液拥有极宽品牌护城河与高分红承诺，但本轮样本中短期业绩承压且估值仍偏高于更优替代 |
| youngor | 雅戈尔 / Youngor | company | 雅戈尔具备男装品牌资产与稳定分红，但地产与投资业务的复杂结构压低了其质量和估值清晰度 |

## 概念（Concepts）

_投资方法论、估值模型、行为金融、宏观框架_

| id | 标题 | domain | summary |
|----|------|--------|---------|
| capital-allocation | 资本配置 / Capital Allocation | strategy | 管理层在多种资金去向之间分配资本以提升长期每股价值的核心能力 |
| barbell-strategy | 杠铃策略 / Barbell Strategy | strategy | 通过“极保守 + 极激进”两端配置主动回避中间风险，以极低回撤换取极端事件中的凸性收益 |
| antifragile | 反脆弱 / Antifragile | methodology | 指系统不仅能承受波动与冲击，还会因波动、不确定性和混乱上升而受益 |
| convexity | 凸性 / Convexity | risk | 指收益对冲击并非线性响应，而会出现“下行有限、上行加速”或相反的非线性放大特征 |
| asset-allocation | 资产配置 / Asset Allocation | strategy | 在股票、债券、现金等大类资产之间分配资金，以匹配目标、期限与风险承受能力 |
| rebalance | 再平衡 / Rebalancing | strategy | 把组合权重拉回目标配置的管理动作，用于控制风险漂移并维持投资纪律 |
| stock-index-futures | 股指期货 / Stock Index Futures | risk | 股指期货以股票指数为标的，通过保证金交易放大名义敞口，核心风险在杠杆和移仓 |
| stock-index-futures-contract-rules | 股指期货合约规则 / Stock Index Futures Contract Rules | risk | IC/IM 合约乘数均为每点200元，最后交易日和交割日为到期月第三个周五并遇假日顺延 |
| risk-reward | 风险收益比 / Risk-Reward Ratio | risk | 衡量一笔机会的潜在收益相对潜在损失是否划算，是仓位与执行纪律的重要输入 |
| insurance-float | 保险浮存金 / Insurance Float | risk | 保险公司先收保费后赔付形成的可投资资金，其价值取决于承保纪律 |
| intrinsic-value | 内在价值 / Intrinsic Value | valuation | 资产或企业未来可分配现金流折现后的经济价值，独立于市场价格 |
| margin-of-safety | 安全边际 / Margin of Safety | risk | 买入价格低于内在价值所留下的缓冲区，用于对抗估值与现实误差 |
| dcf-model | 现金流折现 / DCF Model | valuation | 将企业未来自由现金流按折现率折算为现值的估值方法 |
| fcf | 自由现金流 / Free Cash Flow | valuation | 企业在维持经营与资本开支后可自由分配的现金，是 DCF 估值的重要输入 |
| distributable-cash-balance | 可支配现金结余 / Distributable Cash Balance | valuation | 从真实现金进出判断利润是否能分红，避免被会计利润和应收账款误导 |
| asset-cushion | 存量资产垫 / Asset Cushion | valuation | 用当前可变现资产扣除真实负债后的价值衡量烟蒂股的静态安全边际 |
| positive-cash-inflow | 正现金流入 / Positive Cash Inflow | valuation | 确认烟蒂股不会在等待资产兑现时继续消耗已有资产垫的现金流过滤器 |
| cigar-butt-investing | 烟蒂投资 / Cigar-butt Investing | methodology | 寻找价格显著低于可确认资产价值的证券，依赖资产垫和兑现路径获得回报 |
| gaap-vs-operating-earnings | GAAP 与经营利润 / GAAP vs. Operating Earnings | company | 区分会计总利润与经营现实的分析框架，适合用于理解复杂控股公司的利润口径 |
| moat | 护城河 / Economic Moat | company | 企业在竞争中维持高回报与抗侵蚀能力的持久结构性优势 |
| guigu-business-model-screen | 龟龟商业模式筛选 / Guigui Business Model Screen | company | 用六问判断高股息公司的利润稳定性、现金质量和股息可预测性 |
| roe | 净资产收益率 / ROE | company | 净利润相对于股东权益的回报率，用于衡量企业利用自有资本赚钱的效率 |
| buyback | 回购 / Share Buyback | company | 公司用自有资金买回自身股票，只有当回购价格低于内在价值时才真正提升每股价值 |
| dividend | 股息 / Dividend | company | 公司将部分利润以现金形式返还股东，其价值取决于分红可持续性与资本再配置机会成本 |
| look-through-return-rate | 穿透回报率 / Look-through Return Rate | valuation | 衡量企业利润中能确定以分红或注销回购形式回到股东账户的比例 |
| drawdown | 回撤 / Drawdown | risk | 回撤不仅衡量最坏阶段会亏多少，也衡量资金曲线的复利效率会被破坏到什么程度 |
| diversification | 分散化 / Diversification | risk | 通过持有多个低相关资产或头寸来降低单一判断错误对组合的伤害 |
| position-sizing | 仓位管理 / Position Sizing | risk | 决定单一投资在整体组合中占比的方法，本质上也是在控制回撤对长期复利效率的侵蚀 |
| elasticity-gap | 弹性差 / Elasticity Gap | risk | 在不同市场位置切换高低波动资产，以利用均值回归放大收益或减少损失 |
| loss-aversion | 损失厌恶 / Loss Aversion | psychology | 人对损失的痛感通常强于同等收益的愉悦，因此决策更偏向避免失去 |
| confirmation-bias | 确认偏误 / Confirmation Bias | psychology | 人倾向于搜集、解释和记忆支持既有观点的信息，而忽视反证 |
| narrative-fallacy | 叙事谬误 / Narrative Fallacy | psychology | 把复杂甚至随机事实强行串成因果故事的倾向，会让人高估解释力与确定性 |
| value-investing | 价值投资 / Value Investing | methodology | 以价格低于内在价值为前提，依靠安全边际、研究与耐心获取长期回报的方法 |
| growth-investing | 成长投资 / Growth Investing | methodology | 以未来盈利与收入增速为核心，愿意为扩张潜力和长期空间支付更高估值 |
| momentum | 动量 / Momentum | methodology | 以趋势延续为前提，依靠价格强弱与技术信号进行顺势交易或配置；并补充作为横截面/时序因子的动量定义与动量崩盘风险 |
| factor-investing | 因子投资 / Factor Investing | methodology | 因子是可被定价的横截面/时序收益来源，判定看持续性、普适性、稳健性与可解释性 |
| managed-volatility | 管理波动率 / Managed Volatility | strategy | 管理波动率用预测波动率动态缩放风险暴露，低波动时提高杠杆、高波动时降杠杆以平滑回撤 |
| carry | Carry 因子 / Carry | methodology | Carry 是“价格不变时仅靠持有资产就能拿到的收益率”，平稳期吃利差、危机时易大亏，与动量互补 |
| contrarian | 逆向投资 / Contrarian Investing | methodology | 在市场情绪极端时反向操作，利用恐惧与狂热造成的错误定价寻找机会 |
| mean-reversion | 均值回归 / Mean Reversion | methodology | 认为价格或估值显著偏离历史均值后常会修正，核心在识别偏离而非追随趋势 |
| kelly-criterion | 凯利公式 / Kelly Criterion | risk | 围绕 edge、对数增长与分数凯利展开的仓位框架，实务上常把 Full Kelly 视为理论上限 |
| dollar-cost-averaging | 定投 / Dollar-Cost Averaging | strategy | 按固定金额定期买入资产的规则化方法，核心价值在于降低择时压力并增强长期执行纪律 |

## 来源摘要（Sources）

_每份原始素材的关键提取_

| id | 标题 | date | summary |
|----|------|------|---------|
| 2026-05-14-buffett-2025-shareholder-letter | 巴菲特 2025 致股东信 / Buffett 2025 Shareholder Letter | 2025-02-22 | 巴菲特2025股东信聚焦坦诚披露、资本配置、保险浮存金与日本商社投资 |
| 2026-05-15-buffett-2024-shareholder-letter | 巴菲特 2024 致股东信 / Buffett 2024 Shareholder Letter | 2024-02-24 | 2024 股东信强调 Charlie Munger 的结构性作用、经营利润口径、现金储备纪律与日本商社/Oxy 配置样本 |
| 2026-05-15-buffett-2023-shareholder-letter | 巴菲特 2023 致股东信 / Buffett 2023 Shareholder Letter | 2023-02-25 | 2023 股东信强调选择商业模式、可口可乐/运通复利、回购纪律与 Alleghany 带来的浮存金增长 |
| 2026-05-15-buffett-2022-shareholder-letter | 巴菲特 2022 致股东信 / Buffett 2022 Shareholder Letter | 2022-02-26 | 2022 股东信突出 Big Four 结构、苹果 look-through 利润、巨额国债仓位与回购的价格纪律 |
| 2026-05-15-buffett-2021-shareholder-letter | 巴菲特 2021 致股东信 / Buffett 2021 Shareholder Letter | 2021-02-27 | 2021 股东信强调营业利润、PCC 减值、浮存金与苹果/伯克希尔回购共同提升每股价值 |
| 2026-05-15-buffett-2020-shareholder-letter | 巴菲特 2020 致股东信 / Buffett 2020 Shareholder Letter | 2020-02-22 | 2020 股东信摘录重点落在 GAAP 噪音、look-through earnings、保留利润复利与三条收购标准 |
| 2026-05-15-buffett-2018-shareholder-letter | 巴菲特 2018 致股东信 / Buffett 2018 Shareholder Letter | 2018-02-24 | 2018 股东信把税改一次性收益、GAAP 新规噪音与 look-through earnings 框架集中讲清楚 |
| 2026-05-15-buffett-2017-shareholder-letter | 巴菲特 2017 致股东信 / Buffett 2017 Shareholder Letter | 2017-02-25 | 2017 股东信把承保纪律、GEICO 成本护城河与伯克希尔制度化配置平台讲得更清楚 |
| 2026-05-15-buffett-2016-shareholder-letter | 巴菲特 2016 致股东信 / Buffett 2016 Shareholder Letter | 2016-02-27 | 2016 股东信强调账面价值弱化、GEICO 成本护城河、浮存金质量与长期生产力视角 |
| 2026-05-15-buffett-2015-shareholder-letter | 巴菲特 2015 致股东信 / Buffett 2015 Shareholder Letter | 2015-02-28 | 2015 股东信重点在账面价值失真、五大经营资产与市场价格终将回归内在价值 |
| 2026-06-18-berkshire-official-shareholder-letter-archive | Berkshire 官方股东信核心价投素材合集 / Berkshire Official Shareholder Letter Archive | 2026-06-18 | Berkshire 官方股东信素材合集，补齐经济商誉、股东回购、所有者收益、浮存金、留存收益与资本配置主线 |
| 2026-05-14-investor-gov-asset-allocation-guide | 资产配置入门导读 / Asset Allocation Guide | 2026-05-14 | 该文将资产配置、分散投资与再平衡作为一套组合管理框架，强调期限与风险承受能力的重要性 |
| 2026-05-15-investopedia-charlie-munger | Charlie Munger 导读 / Charlie Munger Primer | 2026-05-15 | 该文概括芒格生平、与巴菲特的长期合作，以及其对价值投资升级的关键作用 |
| 2026-05-15-investopedia-growth-investing | 成长投资导读 / Growth Investing Primer | 2026-05-15 | 该文将成长投资定义为寻找高增速公司，重点关注盈利增长、ROE 与未来扩张潜力 |
| 2026-05-15-investopedia-momentum-investing | 动量投资导读 / Momentum Investing Primer | 2026-05-15 | 该文把动量投资定义为顺势持有强势资产，强调技术信号、趋势延续与反转风险 |
| 2026-05-15-investopedia-contrarian-investing | 逆向投资导读 / Contrarian Investing Primer | 2026-05-15 | 该文将逆向投资定义为在市场情绪极端时反向操作，核心在识别情绪导致的错误定价 |
| 2026-05-15-investopedia-mean-reversion | 均值回归导读 / Mean Reversion Primer | 2026-05-15 | 该文将均值回归定义为价格偏离历史均值后趋向回归，强调统计偏离与适用边界 |
| 2026-05-15-investopedia-kelly-criterion | 凯利公式导读 / Kelly Criterion Primer | 2026-05-15 | 这篇导读适合建立凯利公式的基础定义，但真正落地还需结合原始论文、半凯利与组合回撤视角 |
| 2026-05-15-investopedia-dollar-cost-averaging | 定投导读 / Dollar-Cost Averaging Primer | 2026-05-15 | 该文将定投定义为固定金额定期买入，强调其降低择时压力而非保证更高收益 |
| 2026-05-15-investopedia-rebalancing | 再平衡导读 / Rebalancing Primer | 2026-05-15 | 该文补充再平衡的日历法、阈值法、优点与限制，强化组合管理框架 |
| 2026-05-15-investopedia-value-investing | 价值投资导读 / Value Investing Primer | 2026-05-15 | 该文补充价值投资的定义、核心原则、与成长/动量的差异及常见误解 |
| 2022-06-22-huatai-ic-index-enhancement-whitepaper-part-1 | 华泰期货 IC 指增白皮书（上篇）/ Huatai IC Index Enhancement Whitepaper Part 1 | 2022-06-22 | 华泰期货用 Q&A 方式系统解释 IC 吃贴水的机制、基差来源、主要风险与建仓展期框架 |
| 2022-07-06-huatai-ic-index-enhancement-whitepaper-part-2 | 华泰期货 IC 指增白皮书（下篇）/ Huatai IC Index Enhancement Whitepaper Part 2 | 2022-07-06 | 华泰期货在下篇中扩展 IC 吃贴水与定投、海外股指期货、商品期货、基差周期和备忘信息的关系 |
| 2026-05-21-taleb-barbell-guide | 塔勒布杠铃策略完整指南 / Taleb Barbell Guide | 2026-05-21 | 该研究笔记将塔勒布杠铃策略从肥尾世界观推进到美股/A股期权实操，并强调其目标是降低深回撤而非单纯追求最高收益 |
| 2026-05-15-ten-core-stocks-research-report | 十只核心标的深度研究报告 / Ten Core Stocks Research Report | 2026-05-15 | 该报告用护城河、ROE、估值与股东回报框架横向比较十只 A 股标的，并给出分层推荐 |
| 2026-05-14-thedecisionlab-loss-aversion | 损失厌恶导读 / Loss Aversion Primer | 2026-05-14 | 该文用前景理论解释损失厌恶，指出损失痛感通常强于同等收益，并影响保险与投资决策 |
| 2026-05-14-simplypsychology-confirmation-bias | 确认偏误导读 / Confirmation Bias Primer | 2026-05-14 | 该文将确认偏误拆解为搜寻、解释与记忆三层偏向，并给出减轻方法 |
| 2010-08-06-alpha-generation-managed-volatility | Alpha Generation and Risk Smoothing using Managed Volatility | 2010-08-06 | Tony Cooper提出用预测波动率动态调整杠杆，在不提高目标波动的前提下争取杠杆上行并降低回撤 |
| 2026-07-05-guigu-opening-basic-methodology | 龟龟投资组合开篇基础方法论截图摘录 / Guigui Opening Basic Methodology | 2026-07-05 | 龟龟开篇把防御型投资组合拆为流动性保障、现金流打造和极端赔率三步 |
| 2026-07-05-guigu-stock-factor-business-model | 龟龟选股因子1商业模式截图摘录 / Guigui Stock Factor Business Model | 2026-07-05 | 龟龟商业模式因子用六个问题筛出高股息企业的利润稳定性、现金质量和风险边界 |
| 2026-07-05-guigu-stock-factor-look-through-return | 龟龟选股因子2穿透回报率截图摘录 / Guigui Stock Factor Look-through Return | 2026-07-05 | 龟龟穿透回报率把股东真实到手的分红和注销回购作为高息股估值锚 |
| 2026-07-05-guigu-stock-factor-distributable-cash | 龟龟选股因子3可支配现金结余截图摘录 / Guigui Stock Factor Distributable Cash | 2026-07-05 | 龟龟可支配现金结余用真实现金进出替代表面利润，校验企业利润是否能支持分红 |
| 2026-07-05-guigu-position-management-elasticity-gap | 龟龟仓位管理1弹性差与商业模式仓位截图摘录 / Guigui Position Management Elasticity Gap | 2026-07-05 | 龟龟仓位管理把市场位置、个股弹性、商业模式上限、价格和同源风险接成一套仓位规则 |
| 2026-07-05-static-cigar-butt-factor-asset-cushion | 静态价值型烟蒂因子1存量资产垫截图摘录 / Static Cigar-butt Factor Asset Cushion | 2026-07-05 | 静态价值型烟蒂第一要义是用可变现资产扣除真实负债后形成高于市值的存量资产垫 |
| 2026-07-05-static-cigar-butt-factor-positive-cash-inflow | 静态价值型烟蒂因子2正现金流入截图摘录 / Static Cigar-butt Factor Positive Cash Inflow | 2026-07-05 | 静态价值型烟蒂第二要义是企业后续不能消耗资产垫，最好还能持续产生正现金流入 |
| 2026-07-11-bigquant-steady-momentum | 缓步上涨选股策略 / BigQuant Steady Momentum | 2026-04-01 | 低波动趋势来源披露胜率62.09%、盈亏比1.81，改造后待复测 |
| 2026-07-11-bigquant-trend-timing | 日频趋势跟踪与市场择时 / BigQuant Trend Timing | 2026-07-11 | 趋势择时来源披露胜率50.37%、盈亏比2.32，原始口径不同于本地改造 |
| 2026-07-11-bigquant-divergence-reversal | 周期与背驰趋势反转 / BigQuant Divergence Reversal | 2020-03-03 | 背驰反转来源披露胜率69.82%、盈亏比1.65，改造后待通达信复测 |
| 2026-07-11-bigquant-cup-handle | 杯柄形态识别与交易 / BigQuant Cup Handle | 2018-09-04 | 杯柄来源披露30日胜率53.89%、盈亏比1.51，期限不同于本地改造 |
| log-archive-2026-06 | 2026-06 操作日志归档 / June 2026 Operation Log Archive | 2026-06-30 | 归档 2026-06 的知识库与仪表盘操作日志，降低主日志长度并保留历史变更轨迹 |
| log-archive-2026-05 | 2026-05 操作日志归档 / May 2026 Operation Log Archive | 2026-05-31 | 归档 2026-05 的知识库操作日志，降低主日志长度并保留历史变更轨迹 |
| log-archive-2026-05-early | 2026-05 早期操作日志归档 / Early May 2026 Operation Log Archive | 2026-05-14 | 归档 2026-05-13 至 2026-05-14 的知识库初始化与早期素材摄入记录 |

## 分析（Analyses）

_行业研究、估值推演、决策复盘、主题对比_

| id | 标题 | domain | effective_date | summary |
|----|------|--------|---------------|---------|
| buffett-2025-shareholder-letter-framework | 巴菲特 2025 股东信的可迁移投资框架 / Buffett 2025 Shareholder Letter Framework | strategy | 2025-02-22 | 将巴菲特2025股东信提炼为可迁移的错误观、资本配置观和浮存金框架 |
| buffett-shareholder-letters-2020-2024 | 巴菲特股东信 2020-2024 主线提炼 / Buffett Shareholder Letters 2020-2024 | strategy | 2024-02-24 | 2020-2024 股东信反复强调经营利润、浮存金质量、回购纪律、现金储备与商业模式选择，构成一条稳定的方法论主线 |
| buffett-shareholder-letters-2015-2018 | 巴菲特股东信 2015-2018 主线提炼 / Buffett Shareholder Letters 2015-2018 | strategy | 2018-02-24 | 2015-2018 股东信反复强调账面价值失真、浮存金质量、留存利润价值与 GAAP 噪音，为 2020 之后主线奠基 |
| buffett-shareholder-letters-core-value-investing | 巴菲特股东信中的核心价投主线 / Buffett Shareholder Letters Core Value Investing | strategy | 2026-06-18 | 巴菲特股东信的核心价投主线可压缩为经济商誉、所有者收益、内在价值、低成本浮存金、低价回购与留存收益再投资 |
| a-share-ten-core-stocks-202605 | 十只核心标的的横向筛选框架 / A-Share Ten Core Stocks Cross-Sectional Screen | strategy | 2026-05-15 | 真正有吸引力的 A 股价值机会，往往同时具备护城河、可验证 ROE、低估值与现金回报四重条件 |
| kelly-criterion-in-practice | 凯利公式的实战化框架 / Kelly Criterion in Practice | strategy | 2026-05-15 | 将凯利公式转译成可执行的仓位纪律：用 edge、对数增长与分数凯利解释为什么实盘应把 Full Kelly 视为理论上限 |
| kelly-criterion-vs-value-investing | 凯利公式与价值投资的关系 / Kelly Criterion vs. Value Investing | methodology | 2026-05-15 | 价值投资回答“为什么有优势”，凯利公式回答“既然有优势该下多大”，两者应通过安全边际连接起来 |
| when-not-to-use-kelly-criterion | 凯利公式不适用的场景 / When Not to Use the Kelly Criterion | risk | 2026-05-15 | 当赔率不可估、流动性差、相关性高或存在强平约束时，凯利公式容易把偏见和杠杆一起放大 |
| cross-asset-carry-momentum | 跨资产 Carry-Momentum 组合 / Cross-Asset Carry-Momentum | methodology | 2026-06-04 | 跨资产同时暴露 carry 与 momentum 两个低相关因子，用倒波动加权 + vol-targeting 控尾部，并把缓冲带迟滞迁移到 IC/IM 离散操作 |
| a-share-bull-market-high-beta-exit-framework | A股牛市高弹性仓统一退出框架 / A-Share Bull-Market High-Beta Exit Framework | strategy | 2026-07-10 | 用2014年至今的分位数和三项极端信号加价格衰竭确认，统一退出A股金融高弹性仓 |
| tdx-brick-candidate-ranking-framework | 通达信砖型图候选排序框架 / TDX Brick Candidate Ranking Framework | strategy | 2026-07-10 | 把砖型图定位为入池触发器，以板块、相对强度、流动性、尾盘结构和组合约束形成候选排序；所有阈值待回测验证 |

## 组合与策略（Portfolios）

_持仓逻辑、配置策略、再平衡记录_

| id | 标题 | effective_date | summary |
|----|------|---------------|---------|
| ic-im-roll-discount-strategy | IC/IM 滚贴水长期持有策略 / IC-IM Roll Discount Strategy | 2026-05-15 | 以不爆仓为第一原则，用 IC 做底仓、极低估时单次加 IM 的长期指数放大框架 |
| ic-im-roll-discount-operations-manual | IC/IM 滚贴水执行手册 / IC-IM Operations Manual | 2026-06-23 | 集中维护 IC/IM 滚贴水策略的脚本调用、自然语言参数提取和 Agent 后台执行口径 |
| a-share-good-companies-list | 我的 A 股好公司清单 / My A-Share Good Companies List | 2026-05-18 | 将十只标的按护城河来源、质量层级与当前赔率拆成一页可执行的A股好公司候选池总表 |
| moat-evaluation-template | 护城河评估模板 / Moat Evaluation Template | 2026-05-18 | 将护城河来源、财务体现、验证指标、失效信号与仓位表达沉淀成可复用的公司研究母版 |
| personal-position-sizing-framework | 个人仓位管理框架 / Personal Position Sizing Framework | 2026-05-15 | 把凯利、安全边际与回撤约束落成个人仓位纪律：理论满凯利只作上限，实盘默认半凯利以下执行 |
| tiered-position-sizing-template | 分档仓位法模板 / Tiered Position Sizing Template | 2026-05-15 | 将个人仓位纪律拆成观察仓、试错仓、标准仓、完成仓与超配仓五档，降低一次性押注错误的伤害 |
| personal-hybrid-barbell-matrix | 个人混合杠铃投资矩阵 / Personal Hybrid Barbell Matrix | 2026-06-23 | 以国债逆回购保生存、QQQ抓右尾、SPY put防左尾，并叠加高股息、IC/IM 与分阶段执行纪律的个人混合杠铃框架 |
| personal-hybrid-barbell-execution-dashboard | 个人混合杠铃执行仪表盘 / Personal Hybrid Barbell Execution Dashboard | 2026-06-23 | 将个人混合杠铃策略落成生活现金流、组合风险、极端行情动作与从零构建顺序四套执行表 |
| qld-qqq-120ma-tactical-strategy | QLD/QQQ 120 日均线战术策略 / QLD-QQQ 120MA Tactical Strategy | 2026-07-02 | QQQ线上持有QLD、跌破持现金；2006-2026回测显示收益高于QQQ且回撤更低 |
| short-term-momentum-brick-indicator-system | 尾盘绿转红超短动量系统 / Short-term Momentum Brick Indicator System | 2026-07-08 | 用尾盘砖型图绿转红捕捉强板块强势股的隔夜超短动量机会，并用半仓止盈和状态过滤控风险 |
| a-share-tail-short-term-strategy-suite | A股尾盘短线四策略系统 / A-share Tail Short-term Strategy Suite | 2026-07-11 | 将四个公开量化来源统一为尾盘买入、最多三只、最长十日的日线策略，待Windows通达信复测 |
| high-dividend-cashflow-watchlist | 高分红现金流观察候选池 / High Dividend Cashflow Watchlist | 2026-07-09 | 将高分红现金流候选股整理为宽进严买观察池，并补充白酒分红口径修正与 20 万初始配置草案 |
| guigu-cashflow-defensive-investing-framework | 龟龟现金流防御型投资框架 / Guigui Cashflow Defensive Investing Framework | 2026-07-05 | 以半年生活费保障为起点，用高股息现金流替代劳动收入，再用超额现金流参与极端赔率 |
| guigu-position-management-framework | 龟龟仓位管理框架 / Guigui Position Management Framework | 2026-07-05 | 用市场位置、个股弹性、商业模式上限、价格和同源风险决定实际仓位 |
| static-value-cigar-butt-framework | 静态价值型烟蒂投资框架 / Static Value Cigar-butt Framework | 2026-07-05 | 先用存量资产垫确认清算安全边际，再用正现金流入防止资产垫被消耗 |

---

## 待创建页面

_Agent 在摄入过程中会在此记录被 `[[]]` 语法引用但尚未创建的页面_

| id | 被引用次数 | 引用来源 |
|----|-----------|---------|
| （当前为空） |  |  |
