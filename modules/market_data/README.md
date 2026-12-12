# 公共数据接口

`api.py` 是供账本、收盘提醒和短线模块使用的公共接口，提供观察清单、行情刷新、后台任务与 JSON 投影读取能力。`providers.py`、`store.py`、`quotes.py`、`valuation.py` 是其内部实现。

运行行情更新：

```bash
python3 modules/market_data/quotes.py 000858 600036 --history-days 260
python3 modules/market_data/valuation.py
```

数据事实库仍为 `apps/dashboard/data/market-data.db`；前端 JSON 仅是兼容投影，不是事实源。
## 个人监控接口

- `live_quote(symbol)` 读取持仓估值使用的单股行情，服务端解析后仅返回代码、原始报价字符串、币种、来源与时间，不改写批量投影。
- `dividend_candidates()` 合并高分红观察池与既有候选清单。只传递名称和代码。
- `close_market()` 用于收盘提醒。交易日期、未复权价格、正成交量与同日估值由 `close.py` 核验。此处不复用前复权图表价格、实时报价或 Wiki 里的历史估值。详见[提醒规则与来源](../dividend_alerts/README.md)。
