import {request} from "../../utils/api";
import {alertSummary, channelName, Check, checkText, createDraft, Draft, endpoint, fetchAlerts, historyRows,
  metrics, Rule, Status, Stock, thresholds, toRule, updateAlert} from "../../utils/alerts";

type Tap = WechatMiniprogram.TouchEvent;
interface Data {
  busy: boolean;
  loaded: boolean;
  errorMessage: string;
  formError: string;
  editing: boolean;
  requestedSymbol: string;
  draft: Draft;
  choices: Stock[];
  candidates: Stock[];
  rules: (Rule & {criteria: string; latest: string})[];
  summary: string;
  history: ReturnType<typeof historyRows>;
  selectedDate: string;
  nextCursor: string|null;
  lastRun: string;
  pending: string[];
  channels: string;
  preview: string;
  metrics: typeof metrics;
}

interface Methods {
  applyStatus(data: Status): void;
  refresh(): Promise<void>;
  startNew(): void;
  editRule(event: Tap): void;
  cancelEdit(): void;
  onInput(event: WechatMiniprogram.Input): void;
  selectStock(event: Tap): void;
  chooseOption(event: Tap): void;
  changeEnabled(event: WechatMiniprogram.SwitchChange): void;
  saveRule(): Promise<void>;
  previewRule(): Promise<void>;
  toggleRule(event: Tap): Promise<void>;
  deleteRule(): void;
  update(action: "remove" | "save" | "preview", draft: Draft): Promise<void>;
  openDay(event: Tap): void;
  moreHistory(): Promise<void>;
}

function message(error: unknown): string {
  return (error as {message?:string})?.message || "本机提醒服务未连接，请检查本地登录与服务后重试。";
}

Page<Data, Methods>({
  data:{
    requestedSymbol:"", busy:false, loaded:false, errorMessage:"", formError:"", editing:false, draft:createDraft(),
    choices:[], candidates:[], rules:[], summary:"读取中…", history:[], nextCursor:null, selectedDate:"",
    lastRun:"", pending:[], channels:"", preview:"", metrics
  },

  onLoad(options) {
    const symbol = options.symbol || "";
    this.setData({requestedSymbol:/^\d{6}$/.test(symbol) ? symbol : ""});
  },

  onShow() {
    if (!wx.getStorageSync("investment.accessToken")) {
      wx.reLaunch({url:"/pages/login/login"});
      return;
    }
    if (!this.data.editing) void this.refresh();
  },

  applyStatus(status) {
    const last = status.lastRun;
    this.setData({
      loaded:true, editing:false, draft:createDraft(), preview:"", formError:"", errorMessage:"",
      candidates:status.candidates, choices:[], summary:alertSummary(status),
      channels:status.channels.map(name=>channelName[name]).join("、"),
      rules:status.rules.map(rule=>({...rule, criteria:thresholds(rule.limits), latest:rule.last ? checkText(rule.last) : ""})),
      history:historyRows(status), nextCursor:status.nextCursor, selectedDate:status.history[0]?.date || "",
      lastRun:last ? "最近检查 " + last.checkedAt.slice(0,16).replace("T"," ") + (last.reason ? " · "+last.reason : "") : "",
      pending:(last?.results || []).map(item => item.name + " · " + checkText(item))
    });
  },

  async refresh() {
    if (this.data.busy || this.data.editing) return;
    this.setData({busy:true, errorMessage:""});
    try {
      this.applyStatus(await fetchAlerts());
      const symbol = this.data.requestedSymbol;
      if (symbol) {
        const existing = this.data.rules.find(item=>item.symbol === symbol);
        const stock = this.data.candidates.find(item=>item.symbol === symbol);
        const draft = existing ? createDraft(existing) : {...createDraft(),symbol,name:stock?.name || ""};
        this.setData({editing:true,draft,requestedSymbol:""});
      }
    } catch (error) {
      this.setData({errorMessage:message(error), summary:"暂未连接"});
    } finally {
      this.setData({busy:false});
    }
  },

  startNew() {
    if (this.data.busy || !this.data.loaded) return;
    const existing = new Set(this.data.rules.map(rule=>rule.symbol));
    this.setData({draft:createDraft(), editing:true, formError:"", preview:"",
      choices:this.data.candidates.filter(item=>!existing.has(item.symbol))});
    wx.pageScrollTo({scrollTop:0,duration:0});
  },

  editRule(event) {
    const rule = this.data.rules.find(item=>item.symbol === event.currentTarget.dataset.symbol);
    if (!rule || this.data.busy) return;
    this.setData({draft:createDraft(rule), editing:true, formError:"", preview:"", choices:[]});
    wx.pageScrollTo({scrollTop:0,duration:0});
  },

  cancelEdit() {
    if (this.data.busy) return;
    this.setData({draft:createDraft(), editing:false, formError:"", preview:""});
    wx.pageScrollTo({scrollTop:0,duration:0});
  },

  onInput(event) {
    if (this.data.busy) return;
    const key = event.currentTarget.dataset.field;
    if (!["symbol","name","peLow","peHigh","pbLow","pbHigh","priceLow","priceHigh"].includes(key)) return;
    const draft = {...this.data.draft, [key]:event.detail.value};
    let choices = this.data.choices;
    if (key === "symbol") {
      if (draft.version) return;
      const query = draft.symbol.trim();
      const existing = new Set(this.data.rules.map(rule=>rule.symbol));
      choices = this.data.candidates.filter(item=>!existing.has(item.symbol) &&
        (item.symbol.includes(query) || item.name.includes(query)));
      draft.name = choices.find(item=>item.symbol === query)?.name || "";
    }
    this.setData({draft, choices, formError:"", preview:""});
  },

  selectStock(event) {
    const stock = this.data.choices.find(item=>item.symbol === event.currentTarget.dataset.symbol);
    if (!stock || this.data.draft.version || this.data.busy) return;
    this.setData({draft:{...this.data.draft,...stock}, choices:[], formError:"", preview:""});
  },

  chooseOption(event) {
    const {field,value} = event.currentTarget.dataset;
    if (this.data.busy || !["mode","repeat"].includes(field)) return;
    this.setData({draft:{...this.data.draft,[field]:value}, formError:"", preview:""});
  },

  changeEnabled(event) {
    if (!this.data.busy) this.setData({draft:{...this.data.draft, enabled:event.detail.value},preview:""});
  },

  async saveRule() {
    await this.update("save", this.data.draft);
  },

  async previewRule() {
    await this.update("preview", {...this.data.draft,enabled:true});
  },

  async toggleRule(event) {
    const rule = this.data.rules.find(item=>item.symbol === event.currentTarget.dataset.symbol);
    if (rule) await this.update("save", {...createDraft(rule),enabled:!rule.enabled});
  },

  deleteRule() {
    const draft = this.data.draft;
    if (this.data.busy || !draft.version) return;
    wx.showModal({title:"删除提醒", content:`确认移除 ${draft.symbol}？已生成的检查记录会保留。`,
      confirmText:"删除", confirmColor:"#ac392e",
      success:result=>{ if (result.confirm) void this.update("remove",draft); }});
  },

  async update(action, draft) {
    if (this.data.busy) return;
    this.setData({busy:true, formError:"", errorMessage:"", preview:""});
    try {
      const payload = action === "remove" ? {symbol:draft.symbol,version:draft.version} : toRule(draft);
      if (action === "preview") {
        const result = await request<{preview:Check}>(endpoint + "/preview", "POST", payload);
        this.setData({preview:checkText(result.preview)});
      } else {
        this.applyStatus(await updateAlert(action, payload));
        wx.showToast({title:action === "save" ? "提醒已保存" : "提醒已删除", icon:"success"});
        wx.pageScrollTo({scrollTop:0,duration:0});
      }
    } catch (error) {
      if (this.data.editing) this.setData({formError:message(error)});
      else this.setData({errorMessage:message(error)});
    } finally {
      this.setData({busy:false});
    }
  },

  async moreHistory() {
    if (this.data.busy || !this.data.nextCursor) return;
    this.setData({busy:true,errorMessage:""});
    try {
      const status = await fetchAlerts(this.data.nextCursor);
      this.setData({history:this.data.history.concat(historyRows(status)),nextCursor:status.nextCursor});
    } catch (error) {
      this.setData({errorMessage:message(error)});
    } finally {
      this.setData({busy:false});
    }
  },

  openDay(event) {
    const date = event.currentTarget.dataset.date;
    this.setData({selectedDate:this.data.selectedDate === date ? "" : date});
  }
});
