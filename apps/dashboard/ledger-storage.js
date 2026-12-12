// Browser-only safety boundary. Credentials and sync metadata never enter an exported backup.
const LedgerStorage = (() => {
  const cache = new Map();
  const fields = () => [ledgerKey, positionValuationKey, historyKey, valuationKey, historyViewKey];
  const rawValues = () => [...fields(),legacyStorageKey].map(key=>[key,localStorage.getItem(key)]);

  function issue() {
    try {
      const values = rawValues();
      for (const [key, raw] of values) {
        if (key === historyViewKey || raw === null || (key === legacyStorageKey && values[0][1] !== null)) continue;
        if (cache.get(key) === raw) continue;
        try {
          const value = JSON.parse(raw);
          const sample = {ledger:{entries:[],settings:{}}};
          if (key === ledgerKey) sample.ledger = {settings:{}, ...value};
          if (key === historyKey) sample.history = value;
          if (key === positionValuationKey) sample.positionValuations = value;
          if (key === valuationKey) sample.valuation = value;
          if (key === legacyStorageKey) sample.ledger.settings = value;
          validateFullBackupPayload(sample);
          cache.set(key,raw);
        } catch {
          return {key,unreadable:false};
        }
      }
      return null;
    } catch {
      return {unreadable:true};
    }
  }

  function ready(silent = false) {
    if (!issue()) return true;
    if (!silent) showToast("账本暂时只读，请先恢复本地数据。","error");
    return false;
  }

  function assign(key, value) {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  }

  // localStorage has no transactions. Shrinking keys first also frees space for a reverse rollback.
  function replace(changes) {
    const applied = [];
    try {
      const steps = changes.map(([key,value])=>{
        const previous = localStorage.getItem(key);
        return {key,value,previous,growth:(value?.length || 0) - (previous?.length || 0)};
      }).filter(step=>step.value !== step.previous).sort((a,b)=>a.growth-b.growth);
      for (const step of steps) {
        assign(step.key, step.value);
        applied.push(step);
      }
      return true;
    } catch {
      let restored = true;
      for (const step of applied.reverse()) {
        try {
          assign(step.key, step.previous);
        } catch {
          restored = false;
        }
      }
      showToast(restored ? "写入失败，已保留原有数据。请检查浏览器可用空间。" :
        "浏览器拒绝还原部分数据，请先导出原始数据并核对备份。","error");
      return false;
    }
  }

  function capture(keys) {
    const before = keys.map(key=>localStorage.getItem(key));
    return () => ready(true) && keys.every((key,i)=>localStorage.getItem(key) === before[i]);
  }

  function exportRaw() {
    try {
      const data = JSON.stringify({format:"raw-browser-storage", values:Object.fromEntries(rawValues())},null,2);
      downloadText(`invest-recovery-${today()}.json`,data,"application/json");
    } catch {
      showToast("无法导出，请先允许此站点使用浏览器存储。","error");
    }
  }

  function showRecovery(problem) {
    const ledgerOnly = [ledgerKey,legacyStorageKey].includes(problem.key);
    const title = problem.unreadable ? "浏览器存储不可用" : "本地账本需要恢复";
    const reason = problem.unreadable ? "请允许此站点读写本地存储，然后重新检查。"
      : "本地数据无法完整读取，已暂停记账、镜像和同步。建议先导出原始数据留存，再从备份恢复。";
    appRoot.innerHTML = `<section class="paper recovery" data-ledger-recovery>
        <h2 role="alert">${title}</h2><p>${reason}</p>
        <div class="recovery-actions">
          ${problem.unreadable ? "" : `<button type="button" class="primary" data-raw>导出原始数据</button>
            <button type="button" class="soft-button" data-import>导入完整备份</button>`}
          <button type="button" class="plain-button" data-recheck>重新检查</button>
        </div>
        ${ledgerOnly ? `<h3>从本机快照恢复</h3><p>快照只包含流水和账本设置，导入前会再次确认。</p>
          <div data-recovery-snapshots>${ledgerBackupRows()}</div>` : ""}
      </section>`;
    appRoot.querySelector("[data-raw]")?.addEventListener("click", exportRaw);
    appRoot.querySelector("[data-recheck]").onclick = () => render();
    appRoot.querySelector("[data-import]")?.addEventListener("click", () =>
      document.querySelector("#importAllDataFile").click());
  }

  function update() {
    const problem = issue();
    for (const button of document.querySelectorAll("#resetData,#loadSample,#saveSnapshot,#syncCloudData,#exportAllData")) {
      button.disabled = Boolean(problem);
    }
    document.querySelector("[data-entry-menu]").hidden = Boolean(problem);
    return problem;
  }

  return {fields, issue, ready, replace, capture, update, showRecovery};
})();
