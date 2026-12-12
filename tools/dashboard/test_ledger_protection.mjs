// Only called with the disposable HTTP fixture from test_workspace_ui.mjs.
import assert from "node:assert/strict";

const ledger = "hybrid-barbell-dashboard-ledger-v1";
const positions = "hybrid-barbell-dashboard-position-valuation-v1";
const nav = "hybrid-barbell-dashboard-history-v1";
const secret = "hybrid-barbell-dashboard-sync-access-key-v1";
const empty = JSON.stringify({entries:[],settings:{annualExpense:11}});

export async function ledgerProtection(browser, host) {
  const problems = [];
  async function exercise(label, seed, verify) {
    const page = await browser.newPage({viewport:{width:365,height:772},timezoneId:"Asia/Shanghai"});
    page.setDefaultTimeout(3000);
    const errors = [], calls = [];
    page.on("dialog", dialog => dialog.accept());
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/*", route=>{
      const req = route.request();
      calls.push([req.method(),new URL(req.url()).pathname]);
      return req.url().startsWith(host+"/") ? route.continue() : route.abort();
    });
    await page.addInitScript(initial=>{
      if (initial === "denied") {
        Object.defineProperty(window, "localStorage", {get() {throw new DOMException("disabled","SecurityError");}});
      } else {
        for (const [key, value] of Object.entries(initial)) localStorage.setItem(key, value);
      }
    },seed);
    try {
      await page.goto(host+"/apps/dashboard/index.html");
      await verify(page,calls);
      assert.deepEqual(errors,[]);
    } catch (error) {
      problems.push(label + ": " + error.message.slice(0,210));
    } finally {
      await page.close();
    }
  }
  await exercise("corrupt data", {[ledger]:"{broken account", [secret]:"do-not-export"},async (page,calls)=>{
    const recovery = page.locator("[data-ledger-recovery]");
    await recovery.waitFor();
    assert.ok((await recovery.innerText()).includes("账本"));
    assert.equal(await page.locator("[data-total-assets]").count(),0);
    assert.equal(await page.evaluate(()=>saveLedger({entries:[],settings:{}})),false);
    await page.evaluate(()=>manualLedgerBackup());
    assert.equal(await page.evaluate(k=>localStorage.getItem(k),ledger),"{broken account");
    assert.equal(calls.filter(([method])=>method==="POST").length,0);
    const downloadPromise = page.waitForEvent("download");
    await recovery.getByRole("button",{name:"导出原始数据"}).click();
    const file = await downloadPromise;
    const stream = await file.createReadStream();
    const chunks = [];
    for await (const chunk of stream) chunks.push(chunk);
    const text = Buffer.concat(chunks).toString("utf8");
    assert.ok(text.includes("{broken account"));
    assert.ok(!text.includes("do-not-export"));
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    const upload = page.locator("#importAllDataFile");
    await upload.setInputFiles({name:"invalid.json",mimeType:"application/json",
      buffer:Buffer.from(JSON.stringify({ledger:{entries:[null],settings:{}}}))});
    await page.getByText(/导入失败/).first().waitFor();
    assert.equal(await page.evaluate(k=>localStorage.getItem(k),ledger),"{broken account");
    await upload.setInputFiles({name:"backup.json",mimeType:"application/json",
      buffer:Buffer.from(JSON.stringify({ledger:{entries:[],settings:{annualExpense:7}}}))});
    await recovery.waitFor({state:"detached"});
    assert.equal(await page.evaluate(()=>loadLedger().settings.annualExpense),7);
  });
  await exercise("storage blocked","denied",async page=>{
    await page.locator("[data-ledger-recovery]").waitFor();
    assert.ok((await page.locator("#appRoot").innerText()).includes("浏览器"));
    assert.equal(await page.evaluate(()=>saveLedger({entries:[],settings:{}})),false);
  });
  await exercise("wrong shape",{[ledger]:'{"entries":null,"settings":{}}'},async page=>{
    await page.locator("[data-ledger-recovery]").waitFor();
    assert.equal(await page.evaluate(()=>saveSettings({annualExpense:77})),false);
  });
  await exercise("partial restore",{[ledger]:empty,[positions]:"{}",[nav]:"[]"},async (page,calls)=>{
    const answer = await page.evaluate(keys=>{
      const get = ()=>keys.map(key=>localStorage.getItem(key));
      const before = get();
      const set = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key,value) {
        if (key===keys[1] && value!=="{}") throw new DOMException("simulated full disk","QuotaExceededError");
        set.call(this,key,value);
      };
      try {
        const result = restoreFullBackup({ledger:{entries:[],settings:{annualExpense:22}},
          positionValuations:{demo:{price:2}},history:[{date:"2026-12-11",nav:1}],historyView:"month"});
        return {result,before,after:get(),scheduled:!!ledgerMirrorTimer || !!remoteSyncTimer};
      } finally {
        Storage.prototype.setItem = set;
      }
    },[ledger,positions,nav,"hybrid-barbell-dashboard-history-view-v1","hybrid-barbell-dashboard-valuation-v1"]);
    assert.equal(answer.result,false);
    assert.deepEqual(answer.before,answer.after);
    assert.equal(answer.scheduled,false);
    assert.equal(calls.filter(([method])=>method==="POST").length,0);
  });
  await exercise("manual PB on startup",{[ledger]:empty},async (page,calls)=>{
    await page.waitForLoadState("networkidle");
    assert.equal(calls.some(([,path])=>path==="/api/ic-im-valuation"),false);
    assert.equal(await page.evaluate(k=>localStorage.getItem(k),ledger),empty);
  });
  await exercise("late response",{[ledger]:empty},async page=>{
    const result = await page.evaluate(async ()=>{
      const original = fetchAshareCloseHistory;
      let resolve;
      fetchAshareCloseHistory = ()=>new Promise(done=>{resolve=done;});
      try {
        localStorage.setItem(ledgerKey,JSON.stringify({entries:[],settings:{manualTotalAssets:50}}));
        const task = syncDailyHistory({forceToday:true,render:false});
        localStorage.setItem(ledgerKey,JSON.stringify({entries:[],settings:{manualTotalAssets:14}}));
        localStorage.setItem(historyKey,JSON.stringify([{date:today(),totalAssets:14,nav:1}]));
        resolve({});
        await task;
        return loadHistory().at(-1).totalAssets;
      } finally {
        fetchAshareCloseHistory = original;
      }
    });
    assert.equal(result,14);
  });
  await exercise("stale edit",{[ledger]:JSON.stringify({entries:[{id:"stock",module:"dividend",action:"buy",
    bucket:"高分红股票",date:"2026-12-11",symbol:"600036",quantity:"100",price:"10",amount:0.1}],settings:{}})},async page=>{
    await page.evaluate(()=>setActiveTab("dividend","ledger"));
    await page.locator('[data-action="edit-entry"]').first().click();
    await page.locator('#entryForm [name="note"]').fill("this browser");
    await page.evaluate(k=>{
      const newer = JSON.parse(localStorage.getItem(k));
      newer.entries[0].note = "other window";
      localStorage.setItem(k,JSON.stringify(newer));
    },ledger);
    await page.locator("#entryForm [type=submit]").click();
    assert.equal(await page.evaluate(()=>loadLedger().entries[0].note),"other window");
    assert.equal(await page.locator('#entryForm [name="note"]').inputValue(),"this browser");
    await page.locator("[data-entry-errors]").filter({hasText:/已变化|已修改/}).first().waitFor();
  });
  await exercise("cancel pending mirror",{[ledger]:empty},async page=>{
    const result = await page.evaluate(()=>{
      saveSettings({annualExpense:18});
      document.querySelector("#resetData").click();
      return [localStorage.getItem(ledgerKey),pendingLedgerMirror,!!ledgerMirrorTimer];
    });
    assert.deepEqual(result,[null,null,false]);
  });
  await exercise("sample rollback",{[ledger]:empty,[positions]:"{}"},async page=>{
    const result = await page.evaluate(([ledger,positions])=>{
      const set = Storage.prototype.setItem;
      Storage.prototype.setItem = function(key,value) {
        if (key===positions && value!=="{}") throw new DOMException("simulated quota","QuotaExceededError");
        set.call(this,key,value);
      };
      try {
        document.querySelector("#loadSample").click();
        return {ledger:localStorage.getItem(ledger),scheduled:!!ledgerMirrorTimer};
      } finally {
        Storage.prototype.setItem = set;
      }
    },[ledger,positions]);
    assert.equal(result.ledger,empty);
    assert.equal(result.scheduled,false);
  });
  await exercise("restore backup",{[ledger]:"{malformed"},async page=>{
    await page.route("**/api/ledger?*",route=>route.fulfill({json:{
      ok:true,snapshot:{id:11,ledger:{entries:[],settings:{annualExpense:28}}}
    }}));
    await page.evaluate(()=>restoreLedgerBackup(11));
    assert.equal(await page.evaluate(()=>loadLedger().settings.annualExpense),28);
    assert.equal(await page.locator("[data-ledger-recovery]").count(),0);
  });
  await exercise("local quotes",{[ledger]:empty},async (page,calls)=>{
    await page.route(host+"/api/market-data/quote?*",route=>route.fulfill({json:{
      ok:true,quote:{symbol:"600036",currency:"CNY",price:"33.25",source:"本机测试",trade_time:"20261211150100"}
    }}));
    const quote = await page.evaluate(()=>fetchAshareQuote("600036"));
    assert.equal(quote.price,33.25);
    assert.equal(quote.updatedAt,"20261211150100");
    assert.equal(quote.source,"本机测试");
    assert.equal(await page.evaluate(()=>[...document.scripts].some(script=>new URL(script.src).host!==location.host)),false);
  });
  await exercise("manual price wins",{[ledger]:JSON.stringify({entries:[{id:"stock",module:"dividend",action:"buy",
    bucket:"高分红股票",date:"2026-12-11",symbol:"600036",quantity:"100",price:"10",amount:0.1}],settings:{}})},async page=>{
    const price = await page.evaluate(async ()=>{
      let done;
      const original = fetchPositionQuote;
      const key = summarizeLedger().positions.find(position=>position.symbol==="600036").key;
      try {
        fetchPositionQuote = ()=>new Promise(resolve=>{done=resolve;});
        const request = syncPositionPrice(key);
        savePositionValuations({[key]:{currentPrice:33.22}});
        done({symbol:"600036",price:21.99,source:"测试",updatedAt:"2026-12-11"});
        await request;
        return loadPositionValuations()[key].currentPrice;
      } finally {
        fetchPositionQuote = original;
      }
    });
    assert.equal(price,33.22);
  });
  assert.deepEqual(problems,[]);
  console.log("Ledger corruption, recovery, quota rollback, startup and late-response checks passed");
}
