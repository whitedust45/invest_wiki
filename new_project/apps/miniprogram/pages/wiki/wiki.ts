import {request} from "../../utils/api";

const route = "/api/v1/wiki";
const filters = [
  {key:"",text:"全部"}, {key:"entity",text:"实体"}, {key:"concept",text:"概念"},
  {key:"portfolio",text:"组合与策略"}, {key:"analysis",text:"分析"}, {key:"source",text:"来源"}
];

interface Link {id:string; title:string; type:string}
interface ListItem extends Link {version:string; summary:string}
interface Source {date?:string; title?:string; context?:string; author?:string; url?:string; publisher?:string; type:string}
interface Article extends ListItem {
  body:string;
  tags:string[];
  status:string;
  effective_date?:string;
  sources:Source[];
  links:Link[];
  backlinks:Link[];
}
interface Data {
  query:string;
  kind:string;
  filters:typeof filters;
  items:ListItem[];
  limit:number;
  article:Article|null;
  paragraphs:{style:string;content:string}[];
  ticker:string;
  busy:boolean;
  errorMessage:string;
  skipped:number;
}
interface Methods {
  onQuery(event:WechatMiniprogram.Input):void;
  search():Promise<void>;
  filter(event:WechatMiniprogram.TouchEvent):void;
  more():void;
  openPage(event:WechatMiniprogram.TouchEvent):Promise<void>;
  backToList():void;
}

// Render text nodes only. Related page ids come from the validated Wiki index.
function paragraphs(article: Article) {
  const names = new Map(article.links.map(link=>[link.id,link.title.split(" / ")[0]]));
  return article.body.split(/\r?\n/).map(line=>line.trim())
    .filter(line=>line && !/^# |^---$|^\|[\s:|-]+\|$|^\x60\x60\x60/.test(line))
    .map(line=>({
      style:line.startsWith("#") ? "heading" : line.startsWith(">") ? "aside" : line.startsWith("|") ? "table" : "paragraph",
      content:line.replace(/^\s*(?:#+|>)\s*/,"").replace(/^[-*]\s/,"• ").replace(/\*\*|\x60/g,"")
        .replace(/\[\[([a-z0-9-]+)(?:\|([^\]]+))?\]\]/gi,(_,id,alias)=>alias || names.get(id) || id)
    }));
}

Page<Data,Methods>({
  data:{query:"",kind:"",filters,items:[],limit:20,article:null,paragraphs:[],ticker:"",busy:false,errorMessage:"",skipped:0},

  onLoad(options) {
    if (!wx.getStorageSync("investment.accessToken")) {
      wx.reLaunch({url:"/pages/login/login"});
      return;
    }
    this.setData({query:(options.q || "").slice(0,120)});
    void this.search();
  },

  onQuery(event) {
    this.setData({query:event.detail.value});
  },

  async search() {
    if (this.data.busy) return;
    this.setData({busy:true,errorMessage:"",article:null});
    try {
      const response = await request<{items:ListItem[];skipped:number}>(route,"GET",
        {q:this.data.query.trim(),kind:this.data.kind});
      this.setData({items:response.items,skipped:response.skipped || 0,limit:20});
    } catch (error) {
      this.setData({items:[],errorMessage:(error as Error)?.message || "无法读取知识库，请检查本地服务后重试。"});
    } finally {
      this.setData({busy:false});
    }
  },

  filter(event) {
    if (this.data.busy) return;
    this.setData({kind:event.currentTarget.dataset.key || ""});
    void this.search();
  },

  more() {
    this.setData({limit:this.data.limit+20});
  },

  async openPage(event) {
    if (this.data.busy) return;
    this.setData({busy:true,errorMessage:""});
    try {
      const {page} = await request<{page:Article}>(route,"GET",{id:event.currentTarget.dataset.id});
      const ticker = page.type === "entity" ? page.tags.find(tag=>/^\d{6}\.(SH|SZ)$/.test(tag))?.slice(0,6) : "";
      this.setData({article:page, paragraphs:paragraphs(page), ticker:ticker || ""});
      wx.pageScrollTo({scrollTop:0,duration:0});
    } catch (error) {
      this.setData({errorMessage:(error as Error)?.message || "暂时无法打开该篇文章。"});
    } finally {
      this.setData({busy:false});
    }
  },

  backToList() {
    if (this.data.busy) return;
    this.setData({article:null,paragraphs:[],ticker:"",errorMessage:""});
    wx.pageScrollTo({scrollTop:0,duration:0});
  }
});
