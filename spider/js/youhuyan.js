// 尤湖沿通用 CMS JavaScript Spider（QuickJS 适配层）
// 仅适用于公开、无需登录且允许访问的标准 CMS JSON API。

let config = { api: "", name: "尤湖沿", userAgent: "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36" };

function text(v, fallback = "") {
  if (v === undefined || v === null) return fallback;
  return String(v);
}
function enc(v) { return encodeURIComponent(text(v)); }
function allowed(name) {
  const s = text(name).toLowerCase();
  return !["成人", "色情", "情色", "AV片", "博彩", "赌博", "赌场", "澳门博彩", "porn", "hentai", "jav", "casino", "betting"].some(x => s.includes(x.toLowerCase()));
}
function rows(root) {
  if (Array.isArray(root?.list)) return root.list;
  if (Array.isArray(root?.data?.list)) return root.data.list;
  return [];
}
function vod(v, detail = false) {
  const out = {
    vod_id: text(v.vod_id),
    vod_name: text(v.vod_name, "未命名资源"),
    vod_pic: text(v.vod_pic),
    vod_remarks: text(v.vod_remarks),
    vod_year: text(v.vod_year)
  };
  if (detail) {
    Object.assign(out, {
      type_name: text(v.type_name),
      vod_area: text(v.vod_area),
      vod_director: text(v.vod_director),
      vod_actor: text(v.vod_actor),
      vod_content: text(v.vod_content),
      vod_play_from: text(v.vod_play_from),
      vod_play_url: text(v.vod_play_url)
    });
  }
  return out;
}
function pageResult(root, page) {
  return {
    page: Number(page) || 1,
    pagecount: Number(root?.pagecount) || Number(page) || 1,
    limit: Number(root?.limit) || 20,
    total: Number(root?.total) || 0,
    list: rows(root).filter(v => allowed(v.vod_name)).map(v => vod(v))
  };
}

export default {
  async init(ext) {
    config = typeof ext === "string" ? JSON.parse(ext || "{}") : (ext || {});
    config.api = text(config.api).trim();
    if (config.api && !config.api.endsWith("/")) config.api += "/";
    config.name = text(config.name, "尤湖沿");
    config.userAgent = text(config.userAgent, "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36");
  },

  async request(query) {
    if (!config.api) throw new Error("请配置 ext.api");
    const url = config.api + (config.api.includes("?") ? "&" : "?") + query;
    const options = { headers: { "User-Agent": config.userAgent, "Accept": "application/json" }, timeout: 15000 };
    const response = typeof http === "function" ? await http(url, options) : req(url, options);
    const body = typeof response === "string" ? response : text(response?.content);
    const parsed = JSON.parse(body);
    if (!parsed || typeof parsed !== "object") throw new Error("CMS 返回格式无效");
    return parsed;
  },

  async home(filter) {
    try {
      const root = await this.request("ac=list");
      const classes = (Array.isArray(root.class) ? root.class : []).map(v => ({
        type_id: text(v.type_id ?? v.id),
        type_name: text(v.type_name ?? v.name)
      })).filter(v => v.type_id && v.type_name && allowed(v.type_name));
      return { class: classes };
    } catch (e) {
      return { class: [], msg: text(e?.message, "分类读取失败") };
    }
  },

  async homeVod() {
    try { return { list: pageResult(await this.request("ac=videolist&pg=1"), 1).list }; }
    catch (e) { return { list: [], msg: text(e?.message, "首页读取失败") }; }
  },

  async category(tid, pg, filter, extend) {
    try {
      const p = Math.max(1, Number(pg) || 1);
      return pageResult(await this.request("ac=videolist&t=" + enc(tid) + "&pg=" + p), p);
    } catch (e) { return { list: [], page: 1, pagecount: 1, msg: text(e?.message, "分类读取失败") }; }
  },

  async search(wd, quick, pg) {
    try {
      const p = Math.max(1, Number(pg) || 1);
      return pageResult(await this.request("ac=videolist&wd=" + enc(wd) + "&pg=" + p), p);
    } catch (e) { return { list: [], page: 1, pagecount: 1, msg: text(e?.message, "搜索失败") }; }
  },

  async detail(id) {
    try {
      const root = await this.request("ac=detail&ids=" + enc(id));
      return { list: rows(root).filter(v => allowed(v.vod_name)).map(v => vod(v, true)) };
    } catch (e) { return { list: [], msg: text(e?.message, "详情读取失败") }; }
  },

  async play(flag, id, flags) {
    const url = text(id).trim();
    if (!/^https?:\/\//i.test(url)) return { parse: 1, url, msg: "播放地址无效" };
    const direct = /\.(m3u8|mp4|mpd|mkv|flv)(\?.*)?$/i.test(url);
    return direct ? { parse: 0, url } : { parse: 1, url };
  }
};
