# 投资研究与账本

## 常用入口

- [项目首页与启动方法](README.md) · [Windows 本地启动](打开投资账本.cmd)
- [全局概览](knowledge/wiki/overview.md) · [全部知识页](knowledge/wiki/index.md) · [术语表](knowledge/schema/glossary.md)
- [高分红候选池](knowledge/wiki/portfolios/high-dividend-cashflow-watchlist.md) · [设置收盘提醒](modules/dividend_alerts/README.md)
- [微信小程序](new_project/README.md) · [本地备份与恢复](modules/ledger/README.md)
- [操作日志](knowledge/wiki/log.md) · [评审记录](docs/reviews/review-comment.md)

## 研究笔记

启动账本后从「知识库」输入公司名称、六位股票代码或多个关键词。默认隐藏草稿，勾选「包含草稿」可查看尚待核实的内容。文章中可跳到相关页面、查看反向引用、核对资料日期和来源。

沪深个股文章可直接进入「设置收盘提醒」。这里只会带入股票代码。研究笔记里的历史估值和价格不参与提醒判断。原始资料保存在 `knowledge/raw/`，本机网页只提供整理后的页面。

## 维护

按 [AGENTS.md](AGENTS.md) 和 `knowledge/schema/` 的约定维护知识库。网页在 `apps/dashboard/`，本机服务与行情模块在 `modules/`，可选同步配置在 `services/sync/`。微信小程序和 Java 后端在 `new_project/`。
