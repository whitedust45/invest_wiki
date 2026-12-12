// A small reader for this repository's Wiki dialect. Never interpret raw HTML.
const WikiReader = (() => {
  const {icon} = Workspace;
  const categories = {"": "全部", entity:"实体", concept:"概念", portfolio:"组合与策略", analysis:"分析", source:"来源", overview:"概览"};
  const shortcuts = ["高分红", "资产配置", "护城河", "IC/IM"];
  const text = value => escapeHtml(value ?? "");
  const shortTitle = title => title.split(" / ")[0];

  async function get(params) {
    if (fileMode()) throw new Error("请启动本地服务后打开知识库");
    const response = await fetchMarketDataApi("/api/wiki?" + new URLSearchParams(params), {cache:"no-store"}, 12000);
    const data = await response.json();
    if (!response.ok || !data.ok) throw new Error(data.message || "无法打开知识库");
    return data;
  }

  function external(url, label) {
    if (/^https?:\/\/[^\\\s]+$/i.test(url))
      return `<a href="${text(url)}" target="_blank" rel="noopener noreferrer">${text(label)} ↗</a>`;
    return text(label);
  }

  function inline(raw, index) {
    const tokens = /\[\[([a-z0-9-]+)(?:#[^|\]\n]*)?(?:\|([^\]\n]*))?\]\]|\[([^\]\n]+)\]\((https?:\/\/[^)\s]+)\)|\x60([^\x60\n]+)\x60|\*\*(.+?)\*\*/gi;
    const result = [];
    let from = 0;
    for (const match of raw.matchAll(tokens)) {
      result.push(text(raw.slice(from, match.index)));
      const [, id, alias, label, url, code, bold] = match;
      if (id) {
        const name = alias || (index.has(id) ? shortTitle(index.get(id)) : id);
        result.push(index.has(id) ? `<button type="button" class="wiki-inline" data-page-id="${text(id)}">${text(name)}</button>` : text(name));
      } else if (url) {
        result.push(external(url, label));
      } else if (code) {
        result.push(`<code>${text(code)}</code>`);
      } else if (bold) {
        result.push(`<strong>${inline(bold, index)}</strong>`);
      }
      from = match.index + match[0].length;
    }
    result.push(text(raw.slice(from)));
    return result.join("");
  }

  function markdown(page) {
    const index = new Map(page.links.map(link => [link.id, link.title]));
    const lines = page.body.split(/\r?\n/);
    const output = [];
    const format = raw => inline(raw, index);
    const cells = row => row.trim().replace(/^\||\|$/g,"").split(/\|(?![^\[]*\]\])/);
    let list = "";
    let code = false;
    for (let i=0; i<lines.length; i++) {
      const line = lines[i].trim();
      const item = line.match(/^(-|\*|\d+[.)])\s+(.*)/);
      const type = item && (/^\d/.test(item[1]) ? "ol" : "ul");
      if (list && type !== list) { output.push(`</${list}>`); list = ""; }
      if (line.startsWith("\x60\x60\x60")) {
        output.push(code ? "</code></pre>" : "<pre><code>");
        code = !code;
      } else if (code) {
        output.push(text(lines[i]) + "\n");
      } else if (!line || (line.startsWith("# ") && !output.length)) {
        continue;
      } else if (item) {
        if (!list) { list = type; output.push(`<${list}>`); }
        output.push(`<li>${format(item[2])}</li>`);
      } else if (line.startsWith("|") && /^\s*\|\s*:?-+/.test(lines[i+1] || "")) {
        output.push('<div class="wiki-table" tabindex="0" role="region" aria-label="数据表"><table><thead><tr>');
        for (const header of cells(line)) output.push(`<th>${format(header.trim())}</th>`);
        output.push("</tr></thead><tbody>");
        i++;
        while (i+1 < lines.length && lines[i+1].trim().startsWith("|")) {
          output.push("<tr>" + cells(lines[++i]).map(cell=>`<td>${format(cell.trim())}</td>`).join("") + "</tr>");
        }
        output.push("</tbody></table></div>");
      } else if (/^#+\s/.test(line)) {
        const level = Math.min(6, Math.max(3, line.match(/^#+/)[0].length + 1));
        output.push(`<h${level}>${format(line.replace(/^#+\s+/,""))}</h${level}>`);
      } else if (line.startsWith(">")) {
        output.push(`<blockquote>${format(line.slice(1).trim())}</blockquote>`);
      } else if (/^---+$/.test(line)) {
        output.push("<hr>");
      } else {
        output.push(`<p>${format(line)}</p>`);
      }
    }
    if (list) output.push(`</${list}>`);
    if (code) output.push("</code></pre>");
    return output.join("");
  }

  function sources(items) {
    return `<section class="wiki-sources">
      <h3>资料来源 · ${items.length}</h3>
      <ol>${items.map(item => {
        const title = item.title || item.context || item.ref || item.provider || item.type || "来源";
        const by = [item.author, item.publisher || item.original_publisher, item.provider, item.metric, item.date]
          .filter(value => value && value !== title).join(" · ");
        return `<li>${external(item.url || "", title)} ${by ? `<small>${text(by)}</small>` : ""}</li>`;
      }).join("")}</ol>
    </section>`;
  }

  function related(title, entries, className) {
    return entries.length ? `<section class="paper link-group ${className}">
      <h3>${title} · ${entries.length}</h3>
      ${entries.map(link => `<button type="button" data-page-id="${text(link.id)}">${text(shortTitle(link.title))}${icon("right")}</button>`).join("")}
    </section>` : "";
  }

  function reading(page, canBack) {
    const ticker = page.type === "entity" && page.tags.find(tag => /^\d{6}\.(SH|SZ)$/i.test(tag));
    const newer = page.links.filter(link => page.superseded_by?.includes(link.id));
    return `<div class="reader-actions">
        <button type="button" data-results class="text-link">${icon("back")}返回检索</button>
        ${canBack ? '<button type="button" data-previous class="text-link">上一篇</button>' : ""}
      </div>
      <div class="reader-grid">
        <article class="paper article-paper">
          <div class="wiki-meta"><span>${categories[page.type]}</span> <time>更新于 ${text(page.version)}</time>
            ${page.effective_date ? " · 资料日期 " + text(page.effective_date) : ""}
          </div>
          <h2 tabindex="-1">${text(page.title)}</h2>
          ${ticker ? `<button type="button" class="soft-button" data-tab="dividend" data-subpage="alerts" data-monitor="${text(ticker.slice(0,6))}">${icon("alerts")}设置收盘提醒</button>` : ""}
          ${page.status === "deprecated" ? `<p class="warn-text">本文已被替代，请参阅新版。</p>${related("新版", newer, "latest") }` : ""}
          ${page.status === "draft" ? '<p class="warn-text">草稿 · 内容尚待核实</p>' : ""}
          <p class="wiki-date-note">文中的估值与价格以原文日期为准。</p>
          <div class="wiki-body">${markdown(page)}</div>
          ${sources(page.sources)}
        </article>
        <aside class="wiki-aside">
          ${related("相关页面", page.links, "forward-links")}
          ${related("引用本文", page.backlinks, "backlinks")}
        </aside>
      </div>`;
  }

  function resultRow(item) {
    return `<button type="button" class="wiki-row" data-page-id="${text(item.id)}">
        <span class="wiki-category type-${text(item.type)}">${categories[item.type]}</span>
        <span class="wiki-excerpt"><strong>${item.status === "draft" ? "草稿 · " : ""}${text(item.title)}</strong><span>${text(item.summary)}</span></span>
        <time>${text(item.version)}</time>${icon("right")}
      </button>`;
  }
  function mount(container, query = "") {
    if (container.querySelector(".wiki-page")) return;
    container.innerHTML = `<div class="wiki-page">
      <div class="wiki-search">
        <section class="paper find-panel">
          <label class="find-box">${icon("search")}
            <input type="search" aria-label="搜索知识库" placeholder="搜索公司、股票代码、概念或正文" maxlength="120">
          </label>
          <div class="find-quick">常用主题${shortcuts.map(word => `<button type="button" data-term="${word}">${word}</button>`).join("")}</div>
        </section>
        <section class="paper wiki-hits">
          <div class="wiki-categories" aria-label="文档分类"></div>
          <div class="wiki-counts">
            <p class="muted-note" role="status">正在查询知识库…</p>
            <label><input type="checkbox" data-drafts>包含草稿</label>
          </div>
          <div class="wiki-list"></div>
        </section>
      </div>
      <div class="wiki-reader" hidden></div>
    </div>`;
    const page = container.querySelector(".wiki-page");
    const search = page.querySelector(".wiki-search");
    const input = page.querySelector("input");
    const filters = page.querySelector(".wiki-categories");
    const status = page.querySelector("[role=status]");
    const list = page.querySelector(".wiki-list");
    const reader = page.querySelector(".wiki-reader");
    const trail = [];
    let version = 0;
    let kind = "";
    let timer;
    const drafts = page.querySelector("[data-drafts]");
    let cursor = null;
    let loaded = 0;
    let returnScroll = 0;
    input.value = query;

    async function find(append = false) {
      clearTimeout(timer);
      const current = ++version;
      status.textContent = "正在检索…";
      if (append) {
        list.querySelector("[data-more]")?.remove();
      } else {
        list.replaceChildren();
        cursor = null;
        loaded = 0;
      }
      try {
        const data = await get({q:input.value.trim(), kind, drafts:drafts.checked ? "1" : "0",
          limit:"20", cursor:cursor || ""});
        if (version !== current || !page.isConnected) return;
        const total = Object.values(data.counts).reduce((sum, count) => sum + count, 0);
        filters.innerHTML = Object.entries(categories).map(([key,label]) =>
          `<button type="button" data-kind="${key}" aria-pressed="${key === kind}">${label}<small>${key ? data.counts[key] || 0 : total}</small></button>`
        ).join("");
        loaded += data.items.length;
        cursor = data.nextCursor;
        status.textContent = (data.total ? `共 ${data.total} 篇${input.value.trim() ? " · 按相关度排列" : ""}` : "没有找到匹配的知识页，试试其他关键词或分类。")
          + (data.skipped ? ` · 有 ${data.skipped} 篇文档未能读取` : "");
        list.insertAdjacentHTML("beforeend", data.items.map(resultRow).join("") + (cursor
          ? `<button class="text-link" type="button" data-more>继续加载（还有 ${data.total-loaded} 篇）</button>` : ""));
      } catch {
        if (version !== current || !page.isConnected) return;
        status.textContent = "知识库暂时不可用，请检查本地服务。";
        list.innerHTML = '<button type="button" class="text-link" data-retry>重新读取</button>';
      }
    }

    async function read(id, back = false) {
      clearTimeout(timer);
      const current = ++version;
      try {
        const result = await get(drafts.checked ? {id, drafts:"1"} : {id});
        if (current !== version || !page.isConnected) return;
        if (!search.hidden) returnScroll = window.scrollY;
        if (back) trail.pop();
        else trail.push(id);
        reader.innerHTML = reading(result.page, trail.length > 1);
        search.hidden = true;
        reader.hidden = false;
        window.scrollTo(0,0);
        reader.querySelector("h2")?.focus({preventScroll:true});
      } catch (error) {
        if (current === version && page.isConnected) showToast(error.message || "读取知识页失败", "error");
      }
    }

    page.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      const attrs = button.dataset;
      if (attrs.pageId) return read(attrs.pageId);
      if ("previous" in attrs && trail.length > 1) return read(trail.at(-2), true);
      if ("results" in attrs) {
        version++;
        reader.hidden = true;
        search.hidden = false;
        trail.length = 0;
        window.scrollTo(0, returnScroll);
        input.focus({preventScroll:true});
      } else if ("more" in attrs) {
        find(true);
      } else if ("kind" in attrs) {
        kind = attrs.kind;
        find();
      } else if (attrs.term) {
        input.value = attrs.term;
        kind = "";
        find();
      } else if ("retry" in attrs) {
        find();
      }
    });
    drafts.addEventListener("change", () => find());
    input.addEventListener("input", () => {
      version++;
      clearTimeout(timer);
      list.replaceChildren();
      status.textContent = "正在检索…";
      timer = setTimeout(find, 155);
    });
    input.addEventListener("keydown", event => { if (event.key === "Enter") find(); });
    find();
  }
  return {mount};
})();
