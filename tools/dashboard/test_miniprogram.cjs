// Exercise actual TypeScript page definitions with a disposable in-memory wx transport.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {createRequire} = require("node:module");
const base = path.resolve(__dirname, "../../new_project/apps/miniprogram");
const read = file => fs.readFileSync(path.join(base, file), "utf-8");
const local = createRequire(path.join(base, "package.json"));
const ts = local("typescript");
require.extensions[".ts"] = function compile(module, filename) {
  module._compile(ts.transpileModule(fs.readFileSync(filename, "utf8"), {
    compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020}
  }).outputText, filename);
};
const app = JSON.parse(read("app.json"));
// Optional offline compilation with the installed WeChat development tools.
const compiler = process.env.WX_COMPILER_DIR;
function compile(name, ext) {
  const windows = process.platform === "win32";
  const exe = (ext === "wxml" ? "wcc" : "wcsc") + (windows ? ".exe" : "");
  const file = "./" + name + "." + ext;
  return require("node:child_process").execFileSync(path.join(compiler,exe), [file],
    {cwd:base, windowsHide:true, encoding:"utf8", maxBuffer:4*1024*1024});
}
function rendered(name, data) {
  const file = "pages/"+name+"/"+name;
  const env = {window:{__webview_engine_version__:0.03},
    __WXML_GLOBAL__:{entrys:{},defines:{},modules:{},ops:[],wxs_nf_init:{},ops_cached:{}},
    console:{log(...args) { throw new Error(args.join(" ")); }}};
  require("node:vm").runInNewContext(compile(file, "wxml"), env, {timeout:3000});
  return JSON.stringify(env.$gwx("./" + file + ".wxml")(data,{}));
}
function validatePackage() {
  for (const file of [...app.pages, "custom-tab-bar/index"]) {
    for (const ext of ["ts","json","wxss","wxml"]) {
      const source = read(file + "." + ext);
      if (ext === "json") JSON.parse(source);
      if (compiler && (ext === "wxml" || ext === "wxss")) compile(file,ext);
    }
  }
  if (compiler) {
    compile("app","wxss");
    console.log("Wechat WXML/WXSS compiled for "+app.pages.length+" pages, tab bar and app styles");
  }
}
const calls = [];
const alerts = "/api/v1/dividend-alerts";
let token = "fixture";
let api;
let confirmation = true;
global.wx = {
  getStorageSync: () => token,
  removeStorageSync() { token = ""; },
  pageScrollTo() {},
  showToast() {},
  showModal({success}) { success({confirm:confirmation}); },
  reLaunch({url}) { calls.push({redirect:url}); },
  request(options) {
    const {url, header, method, data} = options;
    assert.equal(header.Authorization, "Bearer fixture");
    const route = new URL(url).pathname;
    calls.push({route, method, data, header});
    const response = api(route, method, data);
    if (!response) options.fail({errMsg:"request:fail"});
    else options.success({statusCode:response.status || 200, data:structuredClone(response)});
  }
};

function page(name) {
  const file = "pages/" + name + "/" + name;
  assert.ok(app.pages.includes(file),file+" must be registered");
  let definition;
  global.Page = options => {definition = options;};
  local("./" + file + ".ts");
  const view = read(file + ".wxml");
  for (const [, handler] of view.matchAll(/(?:bind|catch):?\w+="(\w+)"/g)) {
    assert.equal(typeof definition[handler], "function", "missing " + file + " handler " + handler);
  }
  const instance = {...definition, data:structuredClone(definition.data), getTabBar:()=>null,
    setData(patch) { Object.assign(this.data,patch); }};
  return instance;
}

const event = (dataset, value) => ({currentTarget:{dataset}, detail:{value}});
const next = () => new Promise(resolve => setImmediate(resolve));

async function testAlerts() {
  const prices = require("./alert_price_cases.json");
  const {createDraft,toRule} = local("./utils/alerts.ts");
  const fromPrice = priceLow=>toRule({...createDraft(),symbol:"000001",priceLow});
  for (const [raw,cents,formatted] of prices.valid) {
    const rule = fromPrice(raw);
    assert.equal(rule.limits.priceCent.low,cents);
    assert.equal(createDraft(rule).priceLow,formatted);
  }
  for (const raw of prices.invalid) assert.throws(()=>fromPrice(raw),raw);
  const screen = page("alerts");
  const state = {
    ok:true, candidates:[{symbol:"600036",name:"招商银行"}], rules:[], history:[], channels:["desktop"],lastRun:null
  };
  let conflict = false;
  api = (route, method, data) => {
    if (route === alerts && method === "GET") return state;
    assert.equal(method, "POST");
    if (route === alerts+"/preview") {
      return {ok:true,preview:{hit:true,matched:["pe"],symbol:data.symbol,date:"2026-12-11",reason:"",
        quote:{pe:"7",pb:"1.1",priceCent:"1050",source:"测试行情"}}};
    }
    if (route === alerts+"/save") {
      if (conflict) return {status:409,message:"其他窗口已修改"};
      if (state.rules.length) assert.equal(data.version, state.rules[0].version);
      state.rules = [{...data,version:"v"+calls.length,last:null}];
    } else if (route === alerts+"/remove") {
      assert.equal(data.version,state.rules[0].version);
      state.rules = [];
    } else assert.fail(route);
    return state;
  };
  token = "";
  screen.onShow();
  await next();
  assert.deepEqual(calls.pop(), {redirect:"/pages/login/login"});
  token = "fixture";
  screen.onShow();
  await next();
  assert.equal(screen.data.rules.length,0);
  screen.onLoad({symbol:"600036"});
  screen.onShow();
  await next();
  assert.equal(screen.data.draft.symbol,"600036");
  assert.equal(screen.data.draft.name,"招商银行");
  assert.equal(screen.data.draft.peLow,"");
  assert.equal(state.rules.length,0);
  screen.cancelEdit();
  screen.startNew();
  assert.equal(screen.data.draft.mode,"any");
  assert.equal(screen.data.draft.repeat,"daily");
  assert.equal(screen.data.draft.peLow,"");
  const input = (field,value) => screen.onInput(event({field},value));
  input("symbol","招商");
  assert.equal(screen.data.choices.length,1);
  screen.selectStock(event({symbol:"600036"}));
  await screen.saveRule();
  assert.match(screen.data.formError,/至少/);
  assert.equal(calls.filter(c=>c.method==="POST").length,0);
  input("peLow","9.05");
  input("pbHigh","1.8");
  input("priceLow","0.011");
  await screen.saveRule();
  assert.match(screen.data.formError,/2 位小数/);
  input("priceLow","10.05");
  if (compiler) {
    const tree = rendered("alerts",screen.data);
    for (const key of ["10.05", "600036", "peLow", "pbHigh", "priceLow", "保存提醒", "仅首次越线"])
      assert.ok(tree.includes(key),key);
  }
  await screen.previewRule();
  assert.match(screen.data.preview,/测试行情/);
  assert.match(screen.data.preview,/2026-12-11/);
  assert.equal(state.rules.length,0);
  screen.chooseOption(event({field:"repeat",value:"crossing"}));
  screen.chooseOption(event({field:"mode",value:"all"}));
  assert.equal(screen.data.preview,"");
  const write = api;
  api = () => null;
  await screen.saveRule();
  assert.equal(screen.data.editing,true);
  const key = calls.at(-1).header["Idempotency-Key"];
  assert.ok(key);
  api = write;
  await screen.saveRule();
  assert.equal(calls.at(-1).header["Idempotency-Key"],key);
  assert.equal(screen.data.editing,false);
  assert.equal(state.rules[0].mode,"all");
  assert.equal(state.rules[0].repeat,"crossing");
  assert.deepEqual(state.rules[0].limits,{pe:{low:"9.05"},pb:{high:"1.8"},priceCent:{low:"1005"}});
  const row = event({symbol:"600036"});
  screen.editRule(row);
  assert.equal(screen.data.draft.priceLow,"10.05");
  input("priceLow","10.09");
  conflict=true;
  await screen.saveRule();
  assert.match(screen.data.formError,/其他窗口/);
  assert.equal(screen.data.draft.priceLow,"10.09");
  assert.equal(screen.data.editing,true);
  conflict=false;
  screen.cancelEdit();
  await screen.toggleRule(row);
  assert.equal(state.rules[0].enabled,false);
  screen.editRule(row);
  confirmation=false;
  screen.deleteRule();
  await next();
  assert.equal(state.rules.length,1);
  confirmation=true;
  screen.deleteRule();
  await next();
  assert.equal(state.rules.length,0);
  assert.equal(screen.data.editing,false);
  assert.ok(calls.at(-1).header["Idempotency-Key"]);
  assert.notEqual(calls.at(-1).header["Idempotency-Key"],key);
  api = (route,method,data)=>({...state,
    history:[{date:data?.cursor ? "2026-12-10" : "2026-12-11",results:[],delivery:{}}],
    nextCursor:data?.cursor ? null : "2026-12-11"});
  await screen.refresh();
  await screen.moreHistory();
  assert.deepEqual(screen.data.history.map(row=>row.date),["2026-12-11","2026-12-10"]);
  assert.equal(screen.data.nextCursor,null);
  api = () => null;
  await screen.refresh();
  assert.ok(screen.data.errorMessage);
  assert.equal(screen.data.busy,false);
}

async function testWiki() {
  const reader=page("wiki");
  const stock={id:"china-merchants-bank",type:"entity",title:"招商银行",version:"2026-05-18",tags:["600036.SH"]};
  const moat={id:"moat",type:"concept",title:"护城河",version:"2026-05-17",tags:[]};
  api = (route,method,query) => {
    assert.equal(route,"/api/v1/wiki");
    assert.equal(method,"GET");
    if(query.id) return {ok:true,page:query.id==="moat" ? {...moat,body:"## 示例",links:[],backlinks:[stock],sources:[]} :
      {...stock,body:"# 招商银行\n\n[[moat|护城河]]",links:[moat],backlinks:[],sources:[{date:"2026-05-15",context:"来源"}]}};
    return {ok:true,items:query.q==="600036" ? [stock] : [], counts:{entity:1}};
  };
  reader.onLoad({q:"600036"});
  await next();
  assert.equal(reader.data.items[0].id,stock.id);
  await reader.openPage(event({id:stock.id}));
  assert.equal(reader.data.ticker,"600036");
  assert.equal(reader.data.article.sources[0].date,"2026-05-15");
  if (compiler) {
    const view = rendered("wiki",reader.data);
    assert.ok(view.includes("护城河") && view.includes("/pages/alerts/alerts?symbol=600036"));
  }
  await reader.openPage(event({id:"moat"}));
  assert.equal(reader.data.article.backlinks[0].id,stock.id);
  assert.equal(reader.data.ticker,"");
  reader.backToList();
  assert.equal(reader.data.query,"600036");
  assert.equal(reader.data.article,null);
  reader.onQuery(event({},"无结果"));
  await reader.search();
  assert.equal(reader.data.items.length,0);
  assert.equal(reader.data.busy,false);
  const draft = {id:"sample",status:"draft",type:"portfolio",title:"测试草稿",links:[],backlinks:[],
    tags:[],body:"## 证据",sources:[{type:"data",provider:"Yahoo Finance",metric:"adjusted close",date:"2026-07-02"}]};
  api = (route,method,query)=>{
    assert.equal(query.drafts,"1");
    if (query.id) return {ok:true,page:draft};
    if (query.cursor) return {ok:true,items:[draft],total:2,nextCursor:null};
    return {ok:true,items:[moat],total:2,nextCursor:"moat"};
  };
  assert.equal(reader.data.includeDrafts,false);
  await reader.toggleDrafts();
  assert.equal(reader.data.includeDrafts,true);
  assert.equal(reader.data.items.length,1);
  await reader.more();
  assert.equal(reader.data.items[1].id,draft.id);
  await reader.openPage(event({id:draft.id}));
  if (compiler) {
    const view = rendered("wiki",reader.data);
    for(const word of ["草稿","Yahoo Finance","adjusted close","2026-07-02"]) assert.ok(view.includes(word),word);
  }
  assert.ok(read("pages/overview/overview.wxml").includes("/pages/wiki/wiki"));
}

async function testLedgerNavigation(){
  const ledger=page("ledger");
  const select = section=>ledger.selectWorkspace(event({section}));
  assert.equal(ledger.data.workspace,"trade");
  api = () => ({items:[]});
  await ledger.loadAccounts();
  assert.equal(ledger.data.workspace,"accounts");
  api = () => ({items:[{accountId:"a",status:"ACTIVE",currency:"CNY",displayName:"测试账户"}]});
  await ledger.loadAccounts();
  select("cash");
  ledger.onCashFlowAmountInput(event({},"125"));
  assert.equal(ledger.data.cashFlowAmountDisplay,"CNY 1.25");
  api = () => ({items:[{accountId:"a",status:"ACTIVE",currency:"CNY",displayName:"人民币"},
    {accountId:"b",status:"ACTIVE",currency:"USD",displayName:"美元"}]});
  await ledger.loadAccounts();
  ledger.onCashFlowSourceChange(event({},1));
  assert.equal(ledger.data.cashFlowAmountDisplay,"USD 1.25");
  ledger.onCashFlowAmountInput(event({},"123456789012345678"));
  assert.equal(ledger.data.cashFlowAmountDisplay,"USD 1234567890123456.78");
  if (compiler) assert.ok(rendered("ledger",ledger.data).includes("USD 1234567890123456.78"));
  ledger.onCashFlowAmountInput(event({},"1.25"));
  assert.equal(ledger.data.cashFlowAmountDisplay,"");
  ledger.onCashFlowAmountInput(event({},"125"));
  ledger.onCashFlowSourceChange(event({},0));
  ledger.onUnitPriceInput(event({},"666"));
  assert.equal(ledger.data.unitPriceDisplay,"CNY 6.66");
  ledger.onTradeAccountChange(event({},1));
  assert.equal(ledger.data.unitPriceDisplay,"USD 6.66");
  ledger.onTradeAccountChange(event({},0));
  select("history");
  select("cash");
  assert.equal(ledger.data.cashFlowAmountCent,"125");
  select("random");
  assert.equal(ledger.data.workspace,"cash");
  if (compiler) {
    for (const [key,heading] of Object.entries({trade:"现货交易录入",cash:"资金操作",accounts:"新增现金账户",
          futures:"CFFEX 期货",option:"买入型期权",corporate:"公司行为",history:"账务流水",tools:"账本导出"})){
      select(key);
      const tree = rendered("ledger",ledger.data);
      assert.ok(tree.includes(heading),heading);
      assert.equal(tree.includes("云端账本快照"),key==="tools");
      assert.equal(tree.includes("现货交易录入"),key==="trade");
    }
  }
  for (const [type,section] of [["TRADE_SELL","trade"],["DIVIDEND","cash"],["CORPORATE_ACTION","corporate"]]){
    select("history");
    ledger.setData({selectedTransaction:{replaceable:true,typeLabel:type,transactionType:type,transactionId:"demo"},
      submissionState:"PREVIEWED",cashFlowSubmissionState:"PREVIEWED",corporateActionSubmissionState:"PREVIEWED"});
    ledger.beginReplacement();
    assert.equal(ledger.data.workspace,section);
    assert.equal(ledger.data.submissionState,"IDLE");
    assert.equal(ledger.data.cashFlowSubmissionState,"IDLE");
    assert.equal(ledger.data.corporateActionSubmissionState,"IDLE");
    if (section==="cash") assert.equal(ledger.data.cashFlowTypes[ledger.data.cashFlowTypeIndex],type);
    if (section==="trade") assert.equal(ledger.data.tradeTypes[ledger.data.tradeTypeIndex],type);
    ledger.setData({submissionState:"PREVIEWED"});
    ledger.cancelReplacement();
    assert.equal(ledger.data.submissionState,"IDLE");
  }
  const preview = {postings:[],accountProvisioning:[],validationWarnings:[]};
  const transport = wx.request;
  ledger.setData({cashFlowTypeIndex:0,instrumentId:"A".repeat(26),quantity:"1",unitPriceCent:"100",
    corporateActionInstrumentId:"A".repeat(26),corporateActionRatioNumerator:"2",corporateActionRatioDenominator:"1"});
  try {
    for(const [kind,state] of [["CashFlow","cashFlowSubmissionState"],["Trade","submissionState"],
        ["CorporateAction","corporateActionSubmissionState"]]){
      let pending;
      wx.request = options=>{ pending = options; };
      ledger.setData({correctionTargetTransactionId:"original"});
      const promise = ledger["preview"+kind]();
      assert.ok(pending?.url.endsWith("/preview"),kind+" should request a preview");
      ledger.cancelReplacement();
      pending.success({statusCode:200,data:preview});
      await promise;
      assert.equal(ledger.data[state],"IDLE","cancel must invalidate pending "+kind+" preview");
      pending = null;
      ledger["confirm"+kind]();
      assert.equal(pending,null,"cancelled replacement cannot create a transaction");
    }
    let pending;
    wx.request = options=>{ pending = options; };
    const promise = ledger.previewCashFlow();
    ledger.onCashFlowAmountInput(event({},"250"));
    pending.success({statusCode:200,data:preview});
    await promise;
    assert.equal(ledger.data.cashFlowSubmissionState,"IDLE","edited amount needs another preview");
    const toConfirm = ledger.previewCashFlow();
    pending.success({statusCode:200,data:preview});
    await toConfirm;
    assert.equal(ledger.data.cashFlowSubmissionState,"PREVIEWED");
    pending = null;
    ledger.setData({strategyKey:"HIGH_DIVIDEND"});
    ledger.confirmCashFlow();
    assert.equal(pending,null,"a changed strategy cannot reuse approval");
    assert.equal(ledger.data.cashFlowSubmissionState,"IDLE");
    const fresh = ledger.previewCashFlow();
    pending.success({statusCode:200,data:preview});
    await fresh;
    ledger.confirmCashFlow();
    const first = pending;
    assert.equal(first.data.amountCent,"250");
    assert.ok(first.header["Idempotency-Key"]);
    first.fail({errMsg:"response lost"});
    await next();
    assert.equal(ledger.data.cashFlowSubmissionState,"RETRYABLE_ERROR");
    const retry = ledger.retryCashFlow();
    assert.notEqual(first,pending);
    assert.equal(pending.header["Idempotency-Key"],first.header["Idempotency-Key"]);
    assert.deepEqual(pending.data,first.data);
    wx.request = transport;
    pending.success({statusCode:200,data:{transactionId:"test"}});
    await retry;
    assert.equal(ledger.data.cashFlowSubmissionState,"SUCCESS");
  } finally {
    wx.request = transport;
  }
}

async function testOverview(){
  const overview = page("overview");
  const template = read("pages/overview/overview.wxml");
  assert.match(template,/url="\/pages\/alerts\/alerts"/);
  assert.match(read("pages/strategy/strategy.wxml"),/url="\/pages\/alerts\/alerts"/);
  assert.match(read("pages/market/market.wxml"),/url="\/pages\/alerts\/alerts"/);
  assert.equal(overview.data.section,"summary");
  const amounts = [{currency:"CNY",netAssetCent:"123456789012345678"},{currency:"USD",netAssetCent:"666"}];
  api = route=>{
    if (route==="/api/v1/me") return {userId:"demo",role:"ADMIN",sessionExpiresAt:"2026-12-12"};
    if (route===alerts) return {rules:[{enabled:true},{enabled:false}],history:[],lastRun:null};
    if (route==="/api/v1/portfolio/summary") return {items:amounts.map(item=>({
      ...item,cashCent:item.netAssetCent,marketValueCent:null,marginCent:"0",positions:[], valuationStatus:"UNVALUED"
    }))};
    return {items:[]};
  };
  await overview.loadCurrentUser();
  assert.deepEqual(overview.data.portfolioItems.map(item=>item.netAssetDisplay),["CNY 1234567890123456.78","USD 6.66"]);
  assert.match(overview.data.alertSummary,/监控中 1/);
  assert.equal(overview.data.loading,false);
  if (compiler) {
    const view = rendered("overview",overview.data);
    assert.ok(view.includes("USD 6.66") && !view.includes("USD USD"));
    assert.ok(view.includes("收盘提醒") && !view.includes("写入 LEGACY_FULL_PATH"));
    const settings = rendered("overview",{...overview.data,section:"settings"});
    assert.ok(settings.includes("写入 LEGACY_FULL_PATH"));
  }
  overview.selectSection(event({section:"valuation"}));
  assert.equal(overview.data.section,"valuation");
  overview.selectSection(event({section:"invalid"}));
  assert.equal(overview.data.section,"valuation");
  const previous = api;
  api = route => route === alerts ? null : previous(route);
  await overview.loadCurrentUser();
  assert.equal(overview.data.portfolioItems.length,2);
  assert.match(overview.data.alertSummary,/未连接/);
  api = () => null;
  await overview.loadCurrentUser();
  assert.equal(token,"fixture","do not log out on temporary network failure");
  assert.equal(overview.data.loading,false);
  assert.ok(overview.data.errorMessage);
  api = () => ({status:401,message:"登录过期"});
  await overview.loadCurrentUser();
  assert.equal(token,"");
  assert.equal(overview.data.loading,false);
  token = "fixture";
}

(async()=>{
  validatePackage();
  await testAlerts();
  await testOverview();
  await testLedgerNavigation();
  await testWiki();
  console.log("Mini Program page tests passed");
})().catch(error=>{ console.error(error); process.exitCode=1; });
