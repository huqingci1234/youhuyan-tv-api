// 尤湖沿 Spider V2 — configurable CMS/JSON adapter
// QuickJS-compatible module for public APIs. No embedded credentials or bypass logic.

const DEFAULT_UA = "YouhuyanSpider/2.0";
let cfg = {};

const str = (v, d = "") => v === undefined || v === null ? d : String(v);
const enc = v => encodeURIComponent(str(v));
const first = (...values) => values.find(v => v !== undefined && v !== null && v !== "");
const obj = v => v && typeof v === "object" && !Array.isArray(v) ? v : {};
const arr = v => Array.isArray(v) ? v : [];

function dataOf(root) {
  const r = obj(root);
  return obj(r.data).list !== undefined || obj(r.data).class !== undefined ? obj(r.data) : r;
}
function pickArray(root, keys) {
  const nodes = [dataOf(root), obj(root)];
  for (const node of nodes) {
    for (const key of keys) {
      if (Array.isArray(node[key])) return node[key];
    }
  }
  return [];
}
function field(row, key, fallback = "") {
  const map = obj(cfg.fields);
  const candidates = [map[key], key];
  for (const candidate of candidates) {
    if (!candidate) continue;
    const value = str(obj(row)[candidate]);
    if (value) return value;
  }
  return fallback;
}
function safeName(name) {
  const value = str(name).toLowerCase();
  const blocked = ["成人", "色情", "情色", "博彩", "赌博", "赌场", "porn", "hentai", "casino", "betting"];
  return !blocked.some(word => value.includes(word));
}
function normalizeVod(row, detail = false) {
  const v = obj(row);
  const out = {
    vod_id: field(v, "id"),
    vod_name: field(v, "name", "未命名资源"),
    vod_pic: field(v, "pic"),
    vod_remarks: field(v, "remarks"),
    vod_year: field(v, "year")
  };
  if (detail) Object.assign(out, {
    type_name: field(v, "type_name"),
    vod_area: field(v, "area"),
    vod_director: field(v, "director"),
    vod_actor: field(v, "actor"),
    vod_content: field(v, "content"),
    vod_play_from: field(v, "play_from"),
    vod_play_url: field(v, "play_url")
  });
  return out;
}
function pageInfo(root, page) {
  const d = dataOf(root);
  const p = Math.max(1, Number(page) || 1);
  return {
    page: p,
    pagecount: Math.max(p, Number(first(d.pagecount, obj(root).pagecount, p)) || p),
    limit: Number(first(d.limit, obj(root).limit, 20)) || 20,
    total: Number(first(d.total, obj(root).total, 0)) || 0
  };
}
function endpoint(kind, params) {
  const endpoints = obj(cfg.endpoints);
  const template = str(endpoints[kind], kind === "home" ? "ac=list" :
    kind === "detail" ? "ac=detail&ids={id}" :
    kind === "search" ? "ac=videolist&wd={wd}&pg={page}" :
    kind === "category" ? "ac=videolist&t={tid}&pg={page}" : "ac=videolist&pg=1");
  return template.replace(/\{(\w+)\}/g, (_, key) => enc(params[key] ?? ""));
}
function buildUrl(query) {
  const base = str(cfg.api).trim();
  if (!/^https?:\/\//i.test(base)) throw new Error("请在 ext.api 配置公开 HTTP/HTTPS API");
  return base + (base.includes("?") ? "&" : "?") + query;
}
async function request(query) {
  const headers = Object.assign({ "User-Agent": str(cfg.userAgent, DEFAULT_UA), "Accept": "application/json" }, obj(cfg.headers));
  const options = { headers, timeout: Math.min(20000, Math.max(3000, Number(cfg.timeout) || 12000)) };
  const url = buildUrl(query);
  const response = typeof http === "function" ? await http(url, options) : req(url, options);
  const body = typeof response === "string" ? response : str(response?.content ?? response?.body);
  const parsed = JSON.parse(body);
  if (!parsed || typeof parsed !== "object") throw new Error("接口返回不是 JSON 对象");
  const code = Number(first(parsed.code, obj(parsed.data).code, 0));
  if (code >= 400) throw new Error(str(parsed.msg, "来源接口返回错误 " + code));
  return parsed;
}
function resultList(root, page) {
  const list = pickArray(root, ["list", "vod", "videos"]);
  return Object.assign(pageInfo(root, page), {
    list: list.filter(v => safeName(field(v, "name"))).map(v => normalizeVod(v))
  });
}

export default {
  async init(ext) {
    cfg = typeof ext === "string" ? JSON.parse(ext || "{}") : obj(ext);
    cfg.api = str(cfg.api).trim().replace(/\/+$/, "");
    cfg.name = str(cfg.name, "尤湖沿");
    cfg.userAgent = str(cfg.userAgent, DEFAULT_UA);
    cfg.fields = obj(cfg.fields);
    cfg.endpoints = obj(cfg.endpoints);
    cfg.headers = obj(cfg.headers);
  },

  async home(filter) {
    try {
      const root = await request(endpoint("home", {}));
      const classes = pickArray(root, ["class", "classes", "category"]).map(row => ({
        type_id: field(row, "type_id", field(row, "id")),
        type_name: field(row, "type_name", field(row, "name"))
      })).filter(row => row.type_id && row.type_name && safeName(row.type_name));
      return { class: classes };
    } catch (e) { return { class: [], msg: str(e?.message, "分类读取失败") }; }
  },

  async homeVod() {
    try { return { list: resultList(await request(endpoint("homeVod", {})), 1).list }; }
    catch (e) { return { list: [], msg: str(e?.message, "首页读取失败") }; }
  },

  async category(tid, pg, filter, extend) {
    const page = Math.max(1, Number(pg) || 1);
    try { return resultList(await request(endpoint("category", { tid, page })), page); }
    catch (e) { return { page, pagecount: page, list: [], msg: str(e?.message, "分类读取失败") }; }
  },

  async search(wd, quick, pg) {
    const page = Math.max(1, Number(pg) || 1);
    try { return resultList(await request(endpoint("search", { wd, page })), page); }
    catch (e) { return { page, pagecount: page, list: [], msg: str(e?.message, "搜索失败") }; }
  },

  async detail(id) {
    try {
      const root = await request(endpoint("detail", { id }));
      return { list: pickArray(root, ["list", "vod", "videos"]).filter(v => safeName(field(v, "name"))).map(v => normalizeVod(v, true)) };
    } catch (e) { return { list: [], msg: str(e?.message, "详情读取失败") }; }
  },

  async play(flag, id, flags) {
    const url = str(id).trim();
    if (!/^https?:\/\//i.test(url)) return { parse: 1, url: "", msg: "播放地址无效" };
    const direct = /\.(m3u8|mp4|mpd|mkv|flv)(\?.*)?$/i.test(url);
    return direct ? { parse: 0, url } : { parse: 1, url };
  }
};
