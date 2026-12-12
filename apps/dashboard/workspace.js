// Shared navigation for the local desktop and mobile ledger.
const Workspace = (() => {
  const paths = {
    overview: "M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z",
    dividend: "M3 9h18v12H3zM3 9l15-6v6M21 13h-6v4h6m-3-2h-.2",
    qqq: "M3 19h18M4 14l5-5 4 3 7-8m0 6V4h-6",
    ic: "M6 3v5m0 9v4m-2-5V8h4v8zm14-3v8m0-18v3m-2 7V6h4v7z",
    put: "M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6",
    reports: "M21 12a9 9 0 1 1-9-9v9zm-5-9v5h5a8 8 0 0 0-5-5z",
    alerts: "M5 10a7 7 0 0 1 14 0v3l2 4H3l2-4zm5 10q2 3 4 0",
    wiki: "M3 5q5-2 9 1 4-3 9-1v15q-5-2-9 1-4-3-9-1zm9 1v15",
    settings: "M3 7h4m5 0h9M3 17h9m5 0h4M7 7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0m5 10a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0",
    right: "m9 5 7 7-7 7", arrow: "M4 12h16m-6-6 6 6-6 6",
    plus: "M12 4v16M4 12h16", close: "M5 5l14 14M19 5 5 19",
    more: "M5 12h.1m6.9 0h.1m6.9 0h.1", clock:"M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zm-9-5v5l3 2",
    eye: "M2 12q10-15 20 0-10 15-20 0zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    hidden: "M2 12q10-15 20 0-10 15-20 0zM3 3l18 18",
    cash:"M3 6h18v12H3zm12 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0z",
    search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0zm-2 5 6 6",
    check: "m4 12 5 5L20 6", back:"M20 12H4m6-6-6 6 6 6",
    refresh: "M3 11a9 9 0 0 1 16-5l2 3m0-6v6h-6m6 4a9 9 0 0 1-16 5l-2-3m0 6v-6h6",
    entry:"M14 5 5 14l-1 6 6-1 9-9zm0 0 3-3 5 5-3 3M14 20h7",
  };
  function icon(name) {
    return `<svg aria-hidden="true" focusable="false" class="wi wi-${name}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="${name === "more" ? 3.3 : 1.7}" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="${paths[name]}"/></svg>`;
  }
  const strategies = [["dividend", "高分红"], ["qqq", "QQQ / QLD"], ["ic", "IC / IM"], ["put", "深度 Put"]];
  const brand = `<svg class="brand-logo" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="11" fill="#11574a"/><path d="M7 25 15 10l5 9 4-6 6 12H26l-2.5-5-4 6-4.6-9-4.1 8Z" fill="#fcfaf2"/><circle cx="24" cy="9" r="2.6" fill="#e2ba78"/></svg>`;
  function nav(tab, text, subpage = "full", glyph = tab, extra = "") {
    return `<button type="button" class="nav-item ${extra}" data-tab="${tab}" data-subpage="${subpage}">${icon(glyph)}<span>${text}</span></button>`;
  }
  const menu = document.querySelector("#workspaceNav");
  menu.innerHTML = `
    <div class="work-brand">${brand}<strong>投资账本</strong></div>
    ${nav("overview", "总览", "home")}
    ${nav("dividend", "收盘提醒", "alerts", "alerts", "nav-alerts")}
    ${nav("wiki", "知识库")}
    <div class="nav-group-label">我的策略</div>
    ${strategies.map(([key, text]) => nav(key, text, "overview", key, key === "dividend" ? "nav-dividend" : "wide-nav")).join("")}
    ${nav("reports", "报表", "charts")}
    <div class="nav-end">${nav("overview", "参数与备份", "settings", "settings")}</div>`;
  const toolbar = document.querySelector("#workbar");
  toolbar.innerHTML = `
    <div class="work-heading"><h1 id="pageTitle">资产总览</h1><span id="workDate"></span></div>
    <div class="work-actions">
      <details class="pop" data-entry-menu>
        <summary class="primary" role="button" aria-label="记一笔">${icon("plus")}记一笔</summary>
        <div class="pop-panel">
          <span>选择记账模块</span>
          <button type="button" data-tab="overview" data-subpage="cash">${icon("cash")}现金池</button>
          ${strategies.map(([key, text]) => `<button type="button" data-tab="${key}" data-subpage="entry">${icon(key)}${text}</button>`).join("")}
        </div>
      </details>
      <details class="pop" data-management>
        <summary class="icon-button" role="button" aria-label="更多操作" title="更多操作">${icon("more")}</summary>
        <div class="pop-panel">
          <span>账本与数据</span>
          <button type="button" data-tab="overview" data-subpage="settings">参数与备份</button>
          <button type="button" id="saveSnapshot">重算今日快照</button>
          <button type="button" id="syncCloudData">云同步</button>
          <button type="button" id="exportAllData">导出全部</button>
          <button type="button" id="importButton">导入备份</button>
          <input type="file" id="importAllDataFile" accept="application/json,.json" hidden />
          <hr><button type="button" id="loadSample">载入示例数据</button>
          <button type="button" id="resetData">清空本地账本</button>
        </div>
      </details>
    </div>`;
  document.querySelector("#workDate").textContent = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai", month: "long", day: "numeric", weekday: "long"
  }).format(new Date());
  const closeMenus = (target) => toolbar.querySelectorAll(".pop[open]").forEach(pop => {
    if (!target || !pop.contains(target) || target.closest("button")) pop.open = false;
  });
  document.addEventListener("click", (e) => {
    if (e.target.closest("#importButton")) document.querySelector("#importAllDataFile").click();
    closeMenus(e.target);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      toolbar.querySelector(".pop[open] summary")?.focus();
      closeMenus();
    }
  });

  function update(tab, subpage) {
    const alerts = tab === "dividend" && subpage === "alerts";
    menu.querySelectorAll(".nav-item").forEach(item => {
      const active = item.dataset.tab === tab &&
        (tab !== "dividend" || (item.dataset.subpage === "alerts") === alerts) &&
        (tab !== "overview" || (item.dataset.subpage === "settings") === (subpage === "settings"));
      item.classList.toggle("is-active", active);
      if (active) item.setAttribute("aria-current", "page");
      else item.removeAttribute("aria-current");
    });
    const tabs = document.querySelector("#sectionTabs");
    const pages = tab === "overview" ? ["home", "snapshot", "cash", "risk", "charts", "actions", "settings", "full"] :
      tab === "reports" ? ["charts", "matrix", "leaderboard", "valuation", "activity", "full"] :
      ["overview", ...(tab === "dividend" ? ["alerts"] : []), "entry", "buckets", ...(tab === "ic" ? ["add"] : []), "valuation", "ledger", "full"];
    tabs.hidden = tab === "wiki" || (tab === "overview" && subpage === "home");
    tabs.innerHTML = tabs.hidden ? "" : pages.map(id =>
      `<button type="button" data-tab="${tab}" data-subpage="${id}" ${id === subpage ? 'aria-current="page"' : ''}>${subpageLabel(tab, id)}</button>`
    ).join("");
    const active = tabs.querySelector("[aria-current]");
    if (active) tabs.scrollLeft = Math.max(0, active.offsetLeft - tabs.clientWidth / 2);
    document.title = document.querySelector("#pageTitle").textContent + " · 投资账本";
  }
  let concealed = false;
  const number = new Intl.NumberFormat("zh-CN", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  function money(wan) {
    if (concealed) return "••••";
    return "¥" + number.format(yuanFromWan(wan));
  }

  function allocation(data) {
    const rows = moduleSummaryRows(data, calculate(data));
    return `<section class="paper allocations">
      <div class="paper-title"><h2>策略资产</h2><button type="button" class="text-link" data-tab="reports" data-subpage="matrix">策略矩阵${icon("right")}</button></div>
      ${rows.map(({ key, value, title, share }) => `
        <button type="button" class="allocation-row" data-tab="${key}" data-subpage="overview">
          <span class="glyph glyph-${key}">${icon(key)}</span>
          <strong>${title}</strong>
          ${!concealed && data.totalAssets > 0 ? `<span class="allocation-ratio"><span>${pct(share)}</span><i style="--weight: ${Math.min(100,Math.max(0,share))}%"></i></span>` : "<span></span>"}
          <span class="asset-value">${money(value)}</span>${icon("right")}
        </button>`).join("")}
    </section>`;
  }

  function activity(entries) {
    const recent = entries.slice().sort((a, b) => compareDate(b.date, a.date)).slice(0, 4);
    return `<section class="paper home-entries">
      <div class="paper-title"><h2>最近流水</h2><button type="button" class="text-link" data-tab="reports" data-subpage="activity">全部流水${icon("right")}</button></div>
      ${recent.length ? recent.map(entry => `<div class="home-entry">
          <time>${escapeHtml(entry.date || "—")}</time>
          <strong>${escapeHtml(entry.name || entry.symbol || entry.bucket || moduleConfigs[entry.module]?.title || "—")}</strong>
          <span>${escapeHtml(actionLabels[entry.action] || entry.action || "—")}</span>
          <span class="asset-value">${money(entry.amount)}</span>
        </div>`).join("") : `<div class="entry-start">${icon("entry")}<span>还没有流水，可以从现金入账开始。</span>
          <button type="button" class="text-link" data-tab="overview" data-subpage="cash">记入现金${icon("arrow")}</button></div>`}
    </section>`;
  }

  function home() {
    const ledger = loadLedger();
    const data = summarizeLedger(ledger);
    const toggle = concealed ? "显示金额" : "隐藏金额";
    appRoot.innerHTML = `<div class="home-page">
      <section class="balance-banner">
        <div class="balance-label">总资产（元）<button type="button" data-conceal title="${toggle}" aria-label="${toggle}">${icon(concealed ? "hidden" : "eye")}</button></div>
        <strong data-total-assets>${money(data.totalAssets)}</strong>
        <div class="balance-metrics">
          <button type="button" data-tab="overview" data-subpage="cash">
            <span>现金余额${icon("right")}</span><strong>${money(data.cashBalance)}</strong>
          </button>
          <div><span>浮动盈亏</span><strong>${money(data.unrealizedPnl)}</strong></div>
          <div><span>近 12 月股息与利息</span><strong>${money(data.annualDividend)}</strong></div>
        </div>
        <button type="button" class="detail-link" data-tab="overview" data-subpage="snapshot">查看明细${icon("right")}</button>
      </section>
      <div class="home-columns">
        ${allocation(data)}
        <div class="home-side">
          <section class="paper home-watch">
            <div class="paper-title"><h2>收盘提醒</h2><span class="check-time">${icon("clock")}交易日 16:30</span></div>
            <div id="watchSummary"><p>自选股的 PE-TTM、PB 与收盘价</p>
              <button type="button" class="soft-button" data-tab="dividend" data-subpage="alerts">管理提醒${icon("arrow")}</button></div>
          </section>
          <button type="button" class="paper wiki-entry" data-tab="wiki">
            <span class="glyph">${icon("wiki")}</span><span><strong>投资知识库</strong><small>查公司、概念和研究笔记</small></span>${icon("right")}
          </button>
        </div>
      </div>
      ${activity(ledger.entries)}
    </div>`;
    DividendAlerts.summary(appRoot.querySelector("#watchSummary"));
    appRoot.querySelector("[data-conceal]").addEventListener("click", () => {
      concealed = !concealed;
      home();
      appRoot.querySelector("[data-conceal]").focus({preventScroll: true});
    });
  }

  return {icon, update, home};
})();
