// Runs an isolated local service and disposable Chromium contexts. No real account access.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { ledgerProtection } from "./test_ledger_protection.mjs";
import { once } from "node:events";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright-core");
const fixture = fileURLToPath(new URL("./ui_fixture.py", import.meta.url));
const service = spawn(process.env.PYTHON || "python", ["-B", "-X", "utf8", fixture], {
  windowsHide: true, stdio: ["pipe", "pipe", "inherit"]
});
let browser;
const errors = [];
try {
  const [port] = await once(service.stdout, "data");
  const host = "http://127.0.0.1:" + String(port).trim();
  browser = await chromium.launch({executablePath: process.env.CHROME_PATH, headless: true});
  for (const width of process.argv.includes("--ledger-only") ? [] : [1366, 390, 320, 768]) {
    const desktop = width >= 768;
    const page = await browser.newPage({viewport: {width, height: 844}, locale: "zh-CN", timezoneId: "Asia/Shanghai"});
    page.setDefaultTimeout(3500);
    page.on("dialog", dialog => dialog.accept());
    page.on("pageerror", error => errors.push(String(error)));
    await page.route("**/*", route => route.request().url().startsWith(host + "/") ? route.continue() : route.abort());
    if (process.env.UI_A11Y) {
      await page.route(host+"/test-axe.js",route=>route.fulfill({
        path:createRequire(import.meta.url).resolve("axe-core/axe.min.js"),contentType:"application/javascript"
      }));
    }
    await page.goto(host + "/apps/dashboard/" + (desktop ? "index-desktop.html" : "index.html"));
    if (process.env.UI_A11Y) {
      await page.addScriptTag({url:host+"/test-axe.js"});
    }
    const checkAccess = async section => {
      if (!process.env.UI_A11Y) return;
      const failures = await page.evaluate(async () => {
        const {violations} = await window.axe.run({runOnly:{type:"tag", values:["wcag2a","wcag2aa","wcag21aa"]}});
        return violations.map(issue=>[issue.id,issue.nodes[0].target,issue.nodes[0].failureSummary]);
      });
      assert.deepEqual(failures, [], "Accessibility at " + width + "px in " + section);
    };
    const button = name => page.getByRole("button", {name, exact: true}).first();
    const fit = async label => assert.equal(await page.evaluate(() =>
      document.documentElement.scrollWidth <= window.innerWidth), true, width + "px " + label);
    await page.getByRole("heading", {name:"资产总览", exact:true}).waitFor();
    await fit("home");
    await checkAccess("home");
    const balance = page.locator("[data-total-assets]");
    await balance.waitFor();
    assert.match(await balance.innerText(), /0\.00/);
    await button("隐藏金额").click();
    assert.equal(await balance.innerText(), "••••");
    await button("显示金额").click();
    assert.match(await balance.innerText(), /0\.00/);
    await button("查看明细").click();
    await page.locator(".wealth-hero").waitFor();
    await page.locator(".nav-item[data-tab=overview]").first().click();
    assert.equal(await page.locator("#resetData").isVisible(), false);
    await button("记一笔").click();
    await page.locator("[data-entry-menu] [data-tab=dividend]").click();
    await page.locator(".entry-panel").waitFor();
    await fit("entry");
    await checkAccess("entry");
    await page.locator(".nav-item[data-tab=overview]").first().click();
    await page.getByRole("heading", {name:"资产总览", exact:true}).waitFor();
    await button("收盘提醒").click();
    if (desktop) {
      const older = "**/api/dividend-alerts*";
      await page.route(older, async route=>{
        const cursor = new URL(route.request().url()).searchParams.get("cursor");
        const response = await route.fetch();
        const data = await response.json();
        data.history = [{date:cursor ? "2026-12-10" : "2026-12-11",delivery:{},results:[]}];
        data.nextCursor = cursor ? null : "2026-12-11";
        await route.fulfill({json:data});
      });
      await button("刷新状态").click();
      await button("查看更早记录").click();
      await page.locator(".watch-history").getByText(/2026-12-10/).first().waitFor();
      assert.ok((await page.locator(".watch-history").innerText()).includes("2026-12-11"));
      await page.unroute(older);
    }
    await button("添加股票").click();
    const popup = page.getByRole("dialog");
    await popup.waitFor();
    const field = name => popup.locator(`[name="${name}"]`);
    await field("symbol").fill("招商");
    await popup.getByRole("button", {name:/招商银行.*600036/}).click();
    assert.equal(await field("symbol").inputValue(),"600036");
    for (const key of ["pe", "pb", "price"]) for (const side of ["Low", "High"])
      assert.equal(await field(key + side).inputValue(),"");
    const condition = name => popup.locator(`input[name="${name}"]:checked`).inputValue();
    assert.equal(await condition("mode"),"any");
    assert.equal(await condition("repeat"),"daily");
    await button("保存提醒").click();
    await popup.getByText(/至少.*阈值/).waitFor();
    await field("peLow").fill("8");
    await field("pbHigh").fill("2.15");
    await field("priceLow").fill("10.059");
    await button("保存提醒").click();
    await popup.getByText(/2 位小数/).waitFor();
    await field("priceLow").fill("10.05");
    await button("预览结果").click();
    await popup.getByText(/2026-12-11/).waitFor();
    assert.match(await popup.innerText(), /命中/);
    assert.match(await popup.innerText(), /隔离样本/);
    await fit("alert dialog");
    await checkAccess("alert dialog");
    const getRules = () => page.evaluate(async()=> (await (await fetch("/api/dividend-alerts")).json()).rules);
    assert.equal((await getRules()).length,0);
    if (desktop) {
      let lostKey;
      await page.route("**/api/dividend-alerts/save", async route=>{
        lostKey = route.request().headers()["idempotency-key"];
        const saved = await route.fetch();
        assert.equal(saved.status(),200);
        await route.abort("failed");
      },{times:1});
      await button("保存提醒").click();
      await popup.getByText(/无法连接提醒服务/).waitFor();
      assert.ok(lostKey,"rule writes carry an idempotency key");
      assert.equal((await getRules()).length,1);
      const replay = page.waitForRequest(req=>req.url().endsWith("/api/dividend-alerts/save"));
      await button("保存提醒").click();
      assert.equal((await replay).headers()["idempotency-key"],lostKey);
    } else {
      await button("保存提醒").click();
    }
    const row = page.locator('[data-alert-symbol="600036"]');
    await row.waitFor();
    assert.deepEqual((await getRules())[0].limits,{pe:{low:"8"},pb:{high:"2.15"},priceCent:{low:"1005"}});
    await fit("alert status");
    await checkAccess("alerts");
    await row.getByRole("button", {name:"编辑"}).click();
    assert.equal(await field("priceLow").inputValue(),"10.05");
    await popup.getByText("全部满足", {exact:true}).click();
    await popup.getByText("仅首次越线", {exact:true}).click();
    await button("保存提醒").click();
    await popup.waitFor({state:"hidden"});
    assert.equal((await getRules())[0].mode,"all");
    assert.equal((await getRules())[0].repeat,"crossing");
    await row.getByRole("button", {name:"暂停"}).click();
    await row.getByRole("button", {name:"启用"}).waitFor();
    assert.equal((await getRules())[0].enabled,false);
    await page.reload();
    if (process.env.UI_A11Y) {
      await page.addScriptTag({url:host+"/test-axe.js"});
    }
    await page.locator("#watchSummary").getByText(/暂停/).waitFor();
    await button("收盘提醒").click();
    await row.getByRole("button", {name:"启用"}).click();
    await row.getByRole("button", {name:"暂停"}).waitFor();
    await row.getByRole("button", {name:"编辑"}).click();
    await button("删除提醒").click();
    await row.waitFor({state:"detached"});
    assert.equal((await getRules()).length,0);
    await button("知识库").click();
    const search = page.getByRole("searchbox",{name:"搜索知识库"});
    await search.fill("600036");
    await page.locator("[data-page-id=china-merchants-bank]").first().click();
    const article = page.locator(".wiki-reader");
    await article.getByRole("heading", {name:/招商银行/}).first().waitFor();
    assert.match(await article.innerText(), /2026-05-18/);
    await fit("reader");
    await checkAccess("wiki");
    await article.locator(".wiki-body [data-page-id=moat]").first().click();
    await article.getByRole("heading",{name:/护城河/}).first().waitFor();
    await article.locator(".backlinks [data-page-id=china-merchants-bank]").first().click();
    await article.getByRole("heading",{name:/招商银行/}).first().waitFor();
    await button("设置收盘提醒").click();
    await popup.waitFor();
    assert.equal(await field("symbol").inputValue(),"600036");
    assert.equal(await field("peLow").inputValue(),"");
    await button("关闭").click();
    await button("知识库").click();
    await search.fill("竞争优势");
    await page.locator("[data-kind=concept]").click();
    await page.locator(".wiki-list [data-page-id=moat]").first().waitFor();
    await fit("search");
    await search.fill("xxempty999999");
    await page.getByText(/没有找到/).waitFor();
    assert.equal((await getRules()).length,0);
    await page.locator("[data-kind='']").click();
    await search.fill("qld-qqq-120ma-tactical-strategy");
    await page.locator(".wiki-page [role=status]").filter({hasText:/篇|没有找到/}).waitFor();
    const draft = page.locator(".wiki-list [data-page-id=qld-qqq-120ma-tactical-strategy]");
    assert.equal(await draft.count(),0);
    const toggle = page.getByRole("checkbox",{name:"包含草稿"});
    await toggle.check();
    await draft.click();
    await article.getByRole("heading",{name:/QLD/}).first().waitFor();
    const content = await article.innerText();
    for (const word of ["草稿","Yahoo Finance","QQQ/QLD adjusted close daily backtest","2026-07-02"]) {
      assert.ok(content.includes(word), word);
    }
    await button("返回检索").click();
    await toggle.uncheck();
    await draft.waitFor({state:"detached"});
    await search.fill("");
    await page.locator("[data-more]").click();
    await page.waitForFunction(()=>document.querySelectorAll(".wiki-list .wiki-row").length===40);
    if (desktop) {
      await page.route("**/api/wiki?id=overview", route=>route.fulfill({json:{ok:true,page:{
        id:"overview",title:"测试标题",type:"overview",tags:[],version:"2026-12-01",
        body:'<img src=x onerror="window.bad=1"> [外链](javascript:alert(1)) [[evil|<script>]]',
        links:[],backlinks:[],sources:[{url:"javascript:alert(1)",title:"x"}]}}}));
      await search.fill("");
      await page.locator("[data-kind='']").click();
      await page.locator("[data-page-id=overview]").first().click();
      await article.getByText(/测试标题/).first().waitFor();
      assert.equal(await article.locator("img,script,a[href^='javascript:']").count(),0);
    }
    for(const section of ["risk","actions","settings","cash","full"]) {
      await page.evaluate(sub => setActiveTab("overview",sub),section);
      await fit(section);
      if (section === "cash") {
        assert.ok(await page.locator("#cashTransferForm").evaluate(el =>
          el.getBoundingClientRect().top < innerHeight * 0.64), "transfer entry above long reports");
        assert.equal(await page.locator(".allocation-advice").first().getAttribute("tabindex"), "0");
      }
    }
    await page.close();
    console.log("Passed browser checks at " + width + "px");
  }
  await ledgerFlow(browser, host);
  await ledgerProtection(browser, host);
  assert.deepEqual(errors, []);
} finally {
  await browser?.close();
  service.stdin.end();
}
async function ledgerFlow(browser, host) {
  const page = await browser.newPage({viewport:{width:390,height:844}, timezoneId:"Asia/Shanghai"});
  page.setDefaultTimeout(4000);
  page.on("pageerror", error => errors.push(error.message));
  page.on("dialog",dialog=>dialog.accept());
  await page.route("**/*", route=>route.request().url().startsWith(host+"/") ? route.continue() : route.abort());
  await page.goto(host+"/apps/dashboard/index.html");
  const key = "hybrid-barbell-dashboard-ledger-v1";
  const entries = ()=>page.evaluate(k=>JSON.parse(localStorage.getItem(k) || "{}").entries || [],key);
  const visit = (tab,sub)=>page.evaluate(([tab,sub])=>setActiveTab(tab,sub),[tab,sub]);
  await visit("overview","cash");
  const cash=page.locator("#cashTransferForm [name=amountYuan]");
  await cash.fill("10000");
  await page.setViewportSize({width:379,height:604});
  await page.evaluate(()=>window.dispatchEvent(new Event("resize")));
  assert.equal(await cash.inputValue(),"10000","resizing must not clear a transfer form");
  await page.locator("#cashTransferForm [type=submit]").click();
  assert.equal((await entries())[0].amount,1);
  await visit("dividend","entry");
  const entry = page.locator("#entryForm");
  const field = name=>entry.locator(`[name="${name}"]`);
  const save = () => entry.locator("[type=submit]").click();
  await save();
  await entry.locator("[data-entry-errors]").waitFor();
  await field("bucket").selectOption("高分红股票");
  await field("symbol").fill("600036");
  await field("symbol").press("Escape");
  await field("quantity").fill("100");
  await field("price").fill("23.45");
  await field("note").fill("临时示例，仅供测试");
  await page.evaluate(()=>applyValuation({indexes:{}},{render:true,silent:true}));
  assert.equal(await field("price").inputValue(),"23.45","background updates preserve in-progress entries");
  await save();
  let saved=await entries();
  assert.equal(saved.length,2);
  assert.equal(Math.round(saved[1].amount * 1000000),234500);
  await visit("dividend","ledger");
  await page.locator('[data-action="edit-entry"]').first().click();
  await field("price").fill("23.49");
  await save();
  const edited = await entries();
  assert.equal(edited.length,2);
  assert.equal(saved[1].id,edited[1].id);
  assert.equal(Math.round(edited[1].amount*1000000),234900);
  await page.reload();
  assert.deepEqual(await entries(),edited);
  await page.close();
  console.log("Entry validation, creation, edit and reload passed");
}
