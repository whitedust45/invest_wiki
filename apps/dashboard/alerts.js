// Rules and history live on the host. Opening this view or previewing never sends a message.
const DividendAlerts = (() => {
  const {icon} = Workspace;
  const metrics = {pe: "PE-TTM", pb: "PB", priceCent: "收盘价"};
  const channelNames = {desktop: "桌面", pushplus: "微信 · PushPlus", email: "邮件"};
  const deliveryNames = {sent: "已提交", pending: "待发", sending: "发送中", failed: "投递失败"};
  const root = "/api/dividend-alerts";

  const pendingWrites = new Map();

  async function request(action, data, background = false, cursor = "") {
    if (fileMode()) throw new Error("请从本地服务打开账本");
    const options = data ? {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)
    } : {cache: "no-store"};
    const signature = ["save","remove"].includes(action) ? action + options.body : "";
    if (signature) {
      if (!pendingWrites.has(signature)) {
        const bytes = crypto.getRandomValues(new Uint8Array(16));
        pendingWrites.set(signature, Array.from(bytes, byte => byte.toString(16).padStart(2,"0")).join(""));
      }
      options.headers["Idempotency-Key"] = pendingWrites.get(signature);
    }
    const url = action ? root + "/" + action : cursor ? root + "?cursor=" + encodeURIComponent(cursor) : root;
    let response;
    let result;
    try {
      response = await (background ? fetchWithTimeout : fetchMarketDataApi)(
        url, options, action === "preview" ? 45000 : 10000
      );
      result = await response.json();
    } catch {
      throw new Error(action === "preview" ? "暂时无法获取收盘数据，可稍后再预览" : "无法连接提醒服务，请检查本地服务后重试");
    }
    if (signature && response.status < 500) pendingWrites.delete(signature);
    if (!response.ok || !result.ok) throw new Error(result.message || "未能读取收盘提醒，请重新连接");
    return result;
  }

  function currency(cents) {
    const digits = String(cents).padStart(3, "0");
    return digits.slice(0, -2) + "." + digits.slice(-2);
  }

  function cents(yuan) {
    if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(yuan) || !/[1-9]/.test(yuan)) throw new Error("收盘价请填写正数，最多 2 位小数");
    const [whole, part = ""] = yuan.split(".");
    return (whole + part.padEnd(2, "0")).replace(/^0+(?=\d)/, "");
  }

  function value(key, raw) {
    if (raw == null || raw === "") return "—";
    return escapeHtml(key === "priceCent" ? "¥" + currency(raw) : raw);
  }

  function threshold(key, bounds) {
    return [bounds.low && "≤ " + value(key, bounds.low), bounds.high && "≥ " + value(key, bounds.high)]
      .filter(Boolean).join(" 或 ");
  }

  function ruleText(rule) {
    return Object.entries(rule.limits).map(([key, bounds]) => `<span>${metrics[key]} ${threshold(key, bounds)}</span>`).join("");
  }

  function outcome(check) {
    return check.hit === true ? "已命中" : check.hit === false ? "未命中" : "待确认";
  }

  function detail(check) {
    const quote = check.quote;
    return `<div class="quote-line">
      ${quote ? Object.entries(metrics).map(([key, label]) =>
        `<span class="${check.matched.includes(key) ? "target-met" : ""}">${label} ${value(key, quote[key])}</span>`).join("") : ""}
      ${quote ? `<small>${escapeHtml(quote.source)}</small>` : ""}
      ${check.reason ? `<small class="warn-text">${escapeHtml(check.reason)}</small>` : ""}
    </div>`;
  }

  function counts(data) {
    const active = data.rules.filter(rule => rule.enabled).length;
    const paused = data.rules.length - active;
    return `监控中 ${active} 只${paused ? " · 已暂停 " + paused + " 只" : ""}`;
  }

  function runLabel(data) {
    const report = data.history[0];
    if (data.lastRun?.reason && data.lastRun.status !== "empty") return data.lastRun.reason;
    if (!report) return "等待下一次收盘检查";
    return `${report.date} · ${report.results.filter(item => item.hit).length} 只命中`;
  }

  async function summary(target) {
    try {
      const data = await request("", null, true);
      if (!target.isConnected) return;
      const empty = !data.rules.length;
      target.innerHTML = `<div>
        <strong>${empty ? "还没有设置提醒" : counts(data)}</strong>
        <p>${empty ? "可按 PE-TTM、PB 与收盘价设置阈值" : escapeHtml(runLabel(data))}</p>
        </div>
        <button type="button" class="soft-button" data-tab="dividend" data-subpage="alerts">
        ${empty ? icon("plus") + "设置提醒" : "查看提醒" + icon("arrow")}</button>`;
    } catch (error) {
      if (target.isConnected) target.querySelector("p").textContent = error.message;
    }
  }

  function stockRow(rule) {
    const last = rule.last;
    return `<article class="watch-row" data-alert-symbol="${escapeHtml(rule.symbol)}">
      <div class="stock-id">
        <h3>${escapeHtml(rule.name)}</h3>${rule.name !== rule.symbol ? `<small>${escapeHtml(rule.symbol)}</small>` : ""}
        <span class="watch-state ${rule.enabled ? "" : "paused"}">${rule.enabled ? "监控中" : "已暂停"}</span>
      </div>
      <div class="stock-criteria"><div class="rule-values">${ruleText(rule)}</div>
        <small>${rule.mode === "all" ? "全部满足" : "任一满足"} · ${rule.repeat === "crossing" ? "仅首次越线" : "命中日汇总"}</small>
      </div>
      <div class="stock-actions"><button class="text-link" type="button" data-tab="wiki" data-query="${escapeHtml(rule.symbol)}">查笔记</button>
        <button class="plain-button" type="button" data-watch="toggle">${rule.enabled ? "暂停" : "启用"}</button>
        <button class="plain-button" type="button" data-watch="edit">编辑</button></div>
      ${last ? `<div class="stock-latest"><strong>${escapeHtml(last.date)} · ${outcome(last)}</strong>${detail(last)}</div>` : ""}
    </article>`;
  }

  function reportRow(report) {
    const delivery = Object.entries(report.delivery).map(([name, status]) =>
      `<span class="${status === "failed" ? "warn-text" : ""}">${channelNames[name]}${deliveryNames[status]}</span>`).join("");
    return `<details class="report-day">
      <summary><time>${escapeHtml(report.date)}</time>
        <span>${report.results.filter(item => item.hit).length} / ${report.results.length} 命中</span>
        <span class="delivery-line">${delivery || "无需发送"}</span>${icon("right")}</summary>
      ${report.results.map(item => `<div class="report-stock">
        <strong>${escapeHtml(item.name)} · ${escapeHtml(item.symbol)}　${outcome(item)}</strong>
        ${item.hit && !item.notify ? "<small>持续命中，未重复提醒</small>" : ""}
        ${detail(item)}<div class="rule-values">${ruleText(item)}</div></div>`).join("")}
    </details>`;
  }

  function panel(data) {
    const run = data.lastRun;
    return `<section class="paper watch-overview">
      <div class="watch-info">
        <div class="glyph">${icon("alerts")}</div>
        <div><h2>${counts(data)}</h2><p>北京时间 16:30 检查 · ${data.channels.map(key => channelNames[key]).join("、")}通知</p></div>
      </div>
      <div class="watch-controls">
        <button class="icon-button" data-watch="reload" type="button" aria-label="刷新状态" title="刷新状态">${icon("refresh")}</button>
        <button class="primary" data-watch="new" type="button">${icon("plus")}添加股票</button>
      </div>
    </section>
    <section class="paper watch-list">
      <div class="paper-title"><h2>我的自选</h2><span class="muted-note">沪深 A 股</span></div>
      ${data.rules.length ? data.rules.map(stockRow).join("") : `<div class="watch-empty">
        <span class="glyph">${icon("qqq")}</span><strong>添加第一只关注的股票</strong>
        <p>从 ${data.candidates.length} 只候选股中选择，或输入代码。<br>PE-TTM、PB、收盘价至少填写一项，保存后开始监控。</p>
        <button class="soft-button" type="button" data-watch="new">查看候选股${icon("arrow")}</button>
      </div>`}
    </section>
    <section class="paper watch-history">
      <div class="paper-title"><h2>检查记录</h2><span class="muted-note">按交易日倒序</span></div>
      ${run?.checkedAt ? `<p class="run-note">上次检查　${escapeHtml(run.checkedAt.slice(0,16).replace("T"," "))}${run.reason ? " · " + escapeHtml(run.reason) : ""}</p>` : ""}
      ${run?.status === "waiting" ? (run.results || []).map(item => `<div class="report-stock">
        <strong>${escapeHtml(item.name)} · ${outcome(item)}</strong>${detail(item)}</div>`).join("") : ""}
      ${data.history.length ? data.history.map(reportRow).join("") : '<p class="muted-note">暂无收盘记录。启用提醒后，可在这里查看每次检查的数值、来源和发送状态。</p>'}
      ${data.nextCursor ? '<button class="text-link" type="button" data-watch="more">查看更早记录</button>' : ""}
    </section>
    <details class="paper watch-help">
      <summary>${icon("settings")}检查时间与手机通知${icon("right")}</summary>
      <p>本机在北京时间交易日 16:30 检查。数据延迟时，17:15、18:30、20:30 和 21:30 重试，错过的交易日在下次登录或任务运行时补查。停牌、缺失或无效数据不能触发对应条件。</p>
      <p>启用本机计划任务后无需保持页面打开。电脑离线时无法准点提醒，通知也可能受 Windows 勿扰设置影响。重设阈值或重新启用后，从下一次未汇总的收盘开始判断。</p>
      <p>默认使用桌面通知。如需同时接收微信或邮件，在本机 <code>%LOCALAPPDATA%\\InvestWiki\\alerts\\notifications.env</code> 填写 PushPlus 或 SMTP 配置，详见项目内 <code>modules/dividend_alerts/README.md</code>。请勿在页面或 Git 中上传密钥。</p>
    </details>`;
  }
  function limitFields(rule) {
    return Object.entries(metrics).map(([key, label]) => {
      const inputName = key === "priceCent" ? "price" : key;
      const field = (side, text) => {
        const raw = rule?.limits[key]?.[side.toLowerCase()];
        const initial = raw && key === "priceCent" ? currency(raw) : raw;
        return `<input inputmode="decimal" aria-label="${label}${text}" name="${inputName + side}"
          placeholder="不设" maxlength="18" value="${escapeHtml(initial || "")}">`;
      };
      return `<span>${label}${key === "priceCent" ? "（元）" : ""}</span>${field("Low", "下限")}${field("High", "上限")}`;
    }).join("");
  }

  function options(key, title, selected, choices) {
    return `<fieldset class="alert-options"><legend>${title}</legend><div>
      ${Object.entries(choices).map(([value, text]) =>
        `<label><input type="radio" name="${key}" value="${value}" ${value === selected ? "checked" : ""}><span>${text}</span></label>`
      ).join("")}</div></fieldset>`;
  }

  function formHtml(rule) {
    return `<form autocomplete="off" class="alert-form">
      <div class="alert-head">
        <h2 id="alertTitle">${rule ? "编辑提醒" : "添加股票"}</h2>
        <button type="button" class="icon-button" data-cancel aria-label="关闭">${icon("close")}</button>
      </div>
      <div class="alert-body">
        <div class="stock-fields">
          <label>沪深 A 股<input name="symbol" value="${escapeHtml(rule?.symbol || "")}" placeholder="输入代码或搜索名称" maxlength="32" ${rule ? "readonly" : "autofocus"}></label>
          <label>股票名称<input name="name" value="${escapeHtml(rule?.name || "")}" placeholder="可选" maxlength="32"></label>
        </div>
        ${rule ? "" : '<div class="stock-choices" aria-label="候选股票"></div>'}
        <div class="limit-grid"><strong>提醒条件</strong><span>下限 ≤</span><span>上限 ≥</span>${limitFields(rule)}</div>
        <p class="muted-note">收盘价为未复权价格。可只填一侧，等于阈值也算命中。</p>
        <div class="alert-options-grid">
          ${options("mode","指标组合",rule?.mode || "any",{any:"任一满足",all:"全部满足"})}
          ${options("repeat","提醒频率",rule?.repeat || "daily",{daily:"命中日汇总",crossing:"仅首次越线"})}
        </div>
        <p class="muted-note" data-repeat-hint></p>
        <label class="enable-alert"><input type="checkbox" name="enabled" ${!rule || rule.enabled ? "checked" : ""}>启用此提醒</label>
        <div role="status" class="alert-feedback" hidden></div>
      </div>
      <div class="alert-footer">${rule ? '<button type="button" class="text-link" data-remove>删除提醒</button>' : ""}
        <button type="button" class="plain-button" data-preview>预览结果</button>
        <button type="submit" class="primary">保存提醒</button>
      </div>
    </form>`;
  }

  function readForm(form, rule) {
    const fields = new FormData(form);
    const symbol = fields.get("symbol").trim();
    if (!/^[0-9]{6}$/.test(symbol)) throw new Error("请选择候选股或输入沪深 A 股六位代码");
    const limits = {};
    for (const key of Object.keys(metrics)) {
      const inputName = key === "priceCent" ? "price" : key;
      const sides = {};
      for (const side of ["Low","High"]) {
        const input = fields.get(inputName + side).trim();
        if (input) sides[side.toLowerCase()] = key === "priceCent" ? cents(input) : input;
      }
      if (Object.keys(sides).length) limits[key] = sides;
    }
    if (!Object.keys(limits).length) throw new Error("请至少填写一个阈值");
    return {symbol, name: fields.get("name").trim(), mode: fields.get("mode"), repeat: fields.get("repeat"),
      enabled: fields.has("enabled"), limits, version: rule?.version};
  }

  function bindCandidates(form, data) {
    const symbol = form.elements.namedItem("symbol");
    const name = form.elements.namedItem("name");
    const choices = form.querySelector(".stock-choices");
    const current = new Set(data.rules.map(item => item.symbol));
    function search() {
      const query = symbol.value.trim().toLowerCase();
      const matches = data.candidates.filter(item => item.symbol.includes(query) || item.name.toLowerCase().includes(query));
      name.value = matches.find(item => item.symbol === query)?.name || "";
      choices.innerHTML = matches.map(item => `<button type="button" data-stock="${escapeHtml(item.symbol)}" ${current.has(item.symbol) ? "disabled" : ""}>
        ${escapeHtml(item.name)} <small>${escapeHtml(item.symbol)}</small>${current.has(item.symbol) ? " · 已添加" : ""}</button>`).join("");
      choices.hidden = !matches.length;
    }
    symbol.addEventListener("input", search);
    choices.addEventListener("click", event => {
      const candidate = event.target.closest("[data-stock]");
      if (!candidate) return;
      symbol.value = candidate.dataset.stock;
      symbol.dispatchEvent(new Event("input", {bubbles:true}));
      choices.hidden = true;
      form.elements.namedItem("peLow").focus();
    });
    search();
  }

  function editor(page, data, rule) {
    const dialog = document.createElement("dialog");
    dialog.className = "alert-dialog";
    dialog.setAttribute("aria-labelledby","alertTitle");
    dialog.innerHTML = formHtml(rule);
    page.append(dialog);
    const form = dialog.querySelector("form");
    const feedback = form.querySelector(".alert-feedback");
    const hint = form.querySelector("[data-repeat-hint]");
    let busy = false;
    if (!rule) bindCandidates(form, data);
    function changed() {
      feedback.hidden = true;
      hint.textContent = form.elements.namedItem("repeat").value === "crossing"
        ? "首次命中时提醒，连续命中不重复。恢复后再次越线会重新提醒。"
        : "每个命中的交易日汇总一次。同一指标触及任一侧即达标。";
    }
    form.addEventListener("input", changed);
    changed();
    dialog.addEventListener("close", () => dialog.remove(), {once:true});
    form.querySelector("[data-cancel]").addEventListener("click", () => dialog.close());

    async function perform(action) {
      if (busy) return;
      if (action === "remove" && !confirm(`删除 ${rule.name} 的收盘提醒？已生成的检查记录会保留。`)) return;
      busy = true;
      const previewing = action === "preview";
      const frozen = [...form.querySelectorAll("input, button:not(:disabled):not([data-cancel])")];
      try {
        const payload = action === "remove" ? {symbol:rule.symbol, version:rule.version} : readForm(form, rule);
        frozen.forEach(input => input.disabled = true);
        feedback.hidden = false;
        feedback.classList.remove("warn-text");
        feedback.textContent = previewing ? "正在核对最近收盘数据…" : "正在保存…";
        feedback.scrollIntoView({block:"nearest"});
        const result = await request(action, previewing ? {...payload, enabled:true} : payload);
        if (previewing) {
          const check = result.preview;
          feedback.innerHTML = `<strong>${escapeHtml(check.date)} · ${outcome(check)}</strong>　仅预览，不发送通知${detail(check)}`;
        } else if (page.isConnected) {
          dialog.close();
          render(page, result);
          showToast(action === "remove" ? "提醒已删除" : "提醒已保存", "success");
        }
      } catch (error) {
        feedback.classList.add("warn-text");
        feedback.hidden = false;
        feedback.textContent = error.message;
      } finally {
        busy = false;
        frozen.forEach(input => input.disabled = false);
        if (dialog.open) feedback.scrollIntoView({block:"nearest"});
      }
    }
    form.addEventListener("submit", event => { event.preventDefault(); perform("save"); });
    form.querySelector("[data-preview]").addEventListener("click", () => perform("preview"));
    form.querySelector("[data-remove]")?.addEventListener("click", () => perform("remove"));
    dialog.showModal();
  }

  function render(page, data) {
    if (!page.isConnected) return;
    page.innerHTML = panel(data);
    page.onclick = async event => {
      const button = event.target.closest("[data-watch]");
      if (!button || page.hasAttribute("aria-busy")) return;
      const symbol = button.closest("[data-alert-symbol]")?.dataset.alertSymbol;
      const rule = data.rules.find(item => item.symbol === symbol);
      const action = button.dataset.watch;
      if (action === "new" || action === "edit") return editor(page, data, rule);
      page.setAttribute("aria-busy","true");
      button.disabled = true;
      try {
        if (action === "more") {
          const older = await request("", null, false, data.nextCursor);
          button.insertAdjacentHTML("beforebegin", older.history.map(reportRow).join(""));
          data.nextCursor = older.nextCursor;
          if (!data.nextCursor) button.remove();
        } else if (action === "toggle") {
          const {name, limits, mode, repeat, enabled, version} = rule;
          render(page, await request("save", {symbol, name, limits, mode, repeat, version, enabled: !enabled}));
        } else {
          render(page, await request(""));
        }
      } catch (error) {
        showToast(error.message, "error");
      } finally {
        page.removeAttribute("aria-busy");
        button.disabled = false;
      }
    };
  }

  async function mount(container, monitor) {
    if (container.querySelector(".watch-page")) return;
    container.innerHTML = '<div class="watch-page"><p role="status">正在读取本机提醒…</p></div>';
    const page = container.querySelector(".watch-page");
    try {
      const data = await request("");
      render(page, data);
      if (monitor && page.isConnected) {
        const rule = data.rules.find(item => item.symbol === monitor);
        editor(page, data, rule);
        if (!rule) {
          const input = page.querySelector('input[name="symbol"]');
          input.value = monitor;
          input.dispatchEvent(new Event("input", {bubbles:true}));
        }
      }
    } catch (error) {
      page.innerHTML = `<section class="paper"><p role="alert">${escapeHtml(error.message)}</p><button class="text-link" type="button">重试</button></section>`;
      page.querySelector("button").onclick = () => { page.remove(); mount(container, monitor); };
    }
  }

  return {mount, summary};
})();
