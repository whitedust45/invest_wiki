import {request} from "./api";
import {newIdempotencyKey} from "./idempotency";

type Metric = "pe" | "pb" | "priceCent";
type Sides = {low?: string; high?: string};
type Limits = Partial<Record<Metric, Sides>>;

export interface Stock {symbol: string; name: string}
export interface Rule extends Stock {
  version?: string;
  mode: "any" | "all";
  repeat: "daily" | "crossing";
  enabled: boolean;
  limits: Limits;
  last?: Check | null;
}

export interface Check extends Stock {
  date: string;
  hit: boolean | null;
  notify: boolean;
  matched: Metric[];
  reason: string;
  quote: ({source: string} & Partial<Record<Metric, string>>) | null;
  limits?: Limits;
}
export interface Status {
  nextCursor:string|null;
  rules: Rule[];
  history: {date: string; delivery: Record<string, string>; results: Check[]}[];
  channels: string[];
  candidates: Stock[];
  lastRun: {checkedAt: string; status: string; reason?: string; results?: Check[]} | null;
}

export const endpoint = "/api/v1/dividend-alerts";
export const metrics = [
  {key:"pe", label:"PE-TTM", low:"peLow", high:"peHigh"},
  {key:"pb", label:"PB", low:"pbLow", high:"pbHigh"},
  {key:"priceCent", label:"收盘价（元）", low:"priceLow", high:"priceHigh"}
] as const;
export const channelName: Record<string,string> = {desktop:"桌面",pushplus:"微信",email:"邮件"};

export function fetchAlerts(cursor?:string): Promise<Status> {
  return request<Status>(endpoint, "GET", cursor ? {cursor} : undefined);
}

const pendingWrites = new Map<string,string>();
export async function updateAlert(action:"save"|"remove", payload:object): Promise<Status> {
  const signature = action + JSON.stringify(payload);
  const key = pendingWrites.get(signature) || newIdempotencyKey();
  pendingWrites.set(signature,key);
  try {
    const result = await request<Status>(endpoint + "/" + action, "POST", payload, {"Idempotency-Key":key});
    pendingWrites.delete(signature);
    return result;
  } catch (error) {
    const status = (error as {statusCode?:number}).statusCode;
    if (status && status < 500) pendingWrites.delete(signature);
    throw error;
  }
}

export function alertSummary(data: Status): string {
  const active = data.rules.filter(rule=>rule.enabled).length;
  const paused = data.rules.length - active;
  return data.rules.length ? `监控中 ${active} 只${paused ? " · 已暂停 " + paused + " 只" : ""}` : "尚未添加股票";
}

export function createDraft(rule?: Rule) {
  const limits = rule?.limits;
  return {
    symbol:rule?.symbol || "", name:rule?.name || "", version:rule?.version || "",
    mode:rule?.mode || "any", repeat:rule?.repeat || "daily", enabled:rule?.enabled ?? true,
    peLow:limits?.pe?.low || "", peHigh:limits?.pe?.high || "",
    pbLow:limits?.pb?.low || "", pbHigh:limits?.pb?.high || "",
    priceLow:price(limits?.priceCent?.low), priceHigh:price(limits?.priceCent?.high)
  };
}
export type Draft = ReturnType<typeof createDraft>;

function price(raw?: string): string {
  if (!raw) return "";
  const digits = raw.padStart(3,"0");
  return digits.slice(0,-2) + "." + digits.slice(-2);
}

function priceCent(raw: string): string {
  if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(raw) || !/[1-9]/.test(raw)) throw new Error("收盘价请填写正数，最多 2 位小数");
  const [integer, decimal = ""] = raw.split(".");
  return (integer + decimal.padEnd(2, "0")).replace(/^0+(?=\d)/,"");
}

export function toRule(draft: Draft): Rule {
  const symbol = draft.symbol.trim();
  if (!/^\d{6}$/.test(symbol)) throw new Error("请选择候选股或填写六位沪深股票代码");
  const limits: Limits = {};
  for (const field of metrics) {
    const bounds: Sides = {};
    for (const side of ["low", "high"] as const) {
      const value = draft[field[side]].trim();
      if (value) bounds[side] = field.key === "priceCent" ? priceCent(value) : value;
    }
    if (bounds.low || bounds.high) limits[field.key] = bounds;
  }
  if (!Object.keys(limits).length) throw new Error("请至少设置一个阈值");
  return {symbol, name:draft.name.trim(), mode:draft.mode, repeat:draft.repeat, enabled:draft.enabled, limits,
    ...(draft.version ? {version:draft.version} : {})};
}

function value(key: Metric, raw?: string): string {
  if (!raw) return "—";
  return key === "priceCent" ? price(raw) + " 元" : raw;
}

export function thresholds(limits: Limits): string {
  return metrics.map(({key,label})=>{
    const sides = limits[key];
    if (!sides) return "";
    const values = [sides.low && "≤ " + value(key, sides.low), sides.high && "≥ " + value(key,sides.high)];
    return (key === "priceCent" ? "收盘价" : label) + " " + values.filter(Boolean).join(" 或 ");
  }).filter(Boolean).join("  ·  ");
}

export function checkText(check: Check): string {
  const quote = check.quote;
  const details = quote && metrics.map(({key,label}) =>
    (check.matched.includes(key) ? "✓ " : "") + (key === "priceCent" ? "收盘价" : label) + " " + value(key, quote[key])
  ).join("  ·  ");
  const hit = check.hit === true ? "已命中" : check.hit === false ? "未命中" : "待确认";
  return [check.date + " · " + hit, details, quote?.source, check.reason].filter(Boolean).join("\n");
}

export function historyRows(status: Status) {
  const states: Record<string,string> = {sent:"已提交", failed:"发送失败", sending:"发送中", pending:"待发送"};
  return status.history.map(day=>({
    date:day.date, count:day.results.filter(item=>item.hit).length,
    delivery:Object.entries(day.delivery).map(([name,state])=>channelName[name] + states[state]).join(" · ") || "无需发送",
    items:day.results.map(item=>({symbol:item.symbol, name:item.name,
      description:checkText(item), thresholds:item.limits ? thresholds(item.limits) : "",
      repeated:item.hit && !item.notify}))
  }));
}
