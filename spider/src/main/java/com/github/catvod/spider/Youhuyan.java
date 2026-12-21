package com.github.catvod.spider;

import android.content.Context;
import android.net.Uri;

import com.github.catvod.bean.Class;
import com.github.catvod.bean.Vod;
import com.github.catvod.crawler.Spider;
import com.github.catvod.utils.Response;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;

/**
 * Youhuyan's independent CMS adapter.
 * Configuration is supplied through ext; no credentials or third-party rules are embedded.
 */
public class Youhuyan extends Spider {
    private String api = "";
    private String siteName = "尤湖沿";
    private String userAgent = "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36";

    @Override
    public void init(Context context, String extend) {
        try {
            JsonObject ext = JsonParser.parseString(extend == null || extend.isEmpty() ? "{}" : extend).getAsJsonObject();
            api = value(ext, "api", "").trim();
            siteName = value(ext, "name", "尤湖沿");
            userAgent = value(ext, "userAgent", userAgent);
            if (!api.isEmpty() && !api.endsWith("/")) api += "/";
        } catch (Exception ignored) {
            api = "";
        }
    }

    @Override
    public String homeContent(boolean filter) {
        try {
            JsonObject root = request("ac=list");
            JsonArray rows = array(payload(root), "class");
            List<Class> classes = new ArrayList<>();
            for (JsonElement item : rows) {
                JsonObject row = object(item);
                String id = value(row, "type_id", value(row, "id", ""));
                String name = value(row, "type_name", value(row, "name", ""));
                if (!id.isEmpty() && !name.isEmpty() && allowed(name)) classes.add(Class.create().id(id).name(name));
            }
            return Response.create().classes(classes).string();
        } catch (Exception e) {
            return Response.create().classes(new ArrayList<>()).msg(siteName + "：分类读取失败").string();
        }
    }

    @Override
    public String homeVideoContent() {
        try {
            return videoPage(request("ac=videolist&pg=1"), 1);
        } catch (Exception e) {
            return Response.create().vods(new ArrayList<>()).msg(siteName + "：首页读取失败").string();
        }
    }

    @Override
    public String categoryContent(String tid, String pg, boolean filter, HashMap<String, String> extend) {
        try {
            String page = safePage(pg);
            return videoPage(request("ac=videolist&t=" + enc(tid) + "&pg=" + page), Integer.parseInt(page));
        } catch (Exception e) {
            return Response.create().vods(new ArrayList<>()).msg(siteName + "：分类读取失败").string();
        }
    }

    @Override
    public String searchContent(String key, boolean quick, String pg) {
        try {
            String page = safePage(pg);
            return videoPage(request("ac=videolist&wd=" + enc(key) + "&pg=" + page), Integer.parseInt(page));
        } catch (Exception e) {
            return Response.create().vods(new ArrayList<>()).msg(siteName + "：搜索失败").string();
        }
    }

    @Override
    public String detailContent(List<String> ids) {
        try {
            if (ids == null || ids.isEmpty()) return Response.create().vods(new ArrayList<>()).msg("缺少影片 ID").string();
            JsonObject root = request("ac=detail&ids=" + enc(ids.get(0)));
            JsonArray rows = array(payload(root), "list");
            List<Vod> result = new ArrayList<>();
            for (JsonElement item : rows) {
                JsonObject v = object(item);
                if (!allowed(value(v, "vod_name", ""))) continue;
                result.add(toVod(v, true));
            }
            return Response.create().vods(result).string();
        } catch (Exception e) {
            return Response.create().vods(new ArrayList<>()).msg(siteName + "：详情读取失败").string();
        }
    }

    @Override
    public String playerContent(String flag, String id, List<String> vipFlags) {
        String url = id == null ? "" : id.trim();
        if (!isHttp(url)) return Response.notify("播放地址无效或需要站点专用适配");
        String lower = url.toLowerCase(Locale.ROOT);
        boolean direct = lower.matches(".*\\.(m3u8|mp4|mpd|mkv|flv)(\\?.*)?$");
        if (direct) return Response.create().url(url).string();
        return Response.create().parse().url(url).string();
    }

    private JsonObject request(String query) throws Exception {
        if (api.isEmpty()) throw new IllegalStateException("请在 ext.api 配置公开 CMS API 地址");
        String url = api + (api.contains("?") ? "&" : "?") + query;
        String body = net.get(url);
        JsonElement parsed = JsonParser.parseString(body);
        if (!parsed.isJsonObject()) throw new IllegalStateException("接口返回格式不是 JSON 对象");
        return parsed.getAsJsonObject();
    }

    private String videoPage(JsonObject root, int page) {
        JsonArray rows = array(payload(root), "list");
        List<Vod> videos = new ArrayList<>();
        for (JsonElement item : rows) {
            JsonObject v = object(item);
            String name = value(v, "vod_name", "");
            if (!name.isEmpty() && allowed(name)) videos.add(toVod(v, false));
        }
        JsonObject data = payload(root);
        int pageCount = integer(data, "pagecount", integer(root, "pagecount", page));
        return Response.create().vods(videos).put("page", page).put("pagecount", Math.max(page, pageCount)).string();
    }

    private Vod toVod(JsonObject v, boolean detail) {
        String id = value(v, "vod_id", "");
        String name = value(v, "vod_name", "未命名资源");
        Vod vod = Vod.create().id(id).name(name)
                .pic(value(v, "vod_pic", ""))
                .remarks(value(v, "vod_remarks", ""))
                .year(value(v, "vod_year", ""));
        if (detail) {
            vod.typeName(value(v, "type_name", ""))
                .area(value(v, "vod_area", ""))
                .director(value(v, "vod_director", ""))
                .actor(value(v, "vod_actor", ""))
                .content(value(v, "vod_content", ""));
            String from = value(v, "vod_play_from", "");
            String play = value(v, "vod_play_url", "");
            if (!from.isEmpty() && !play.isEmpty()) vod.playFrom(from).playUrl(play);
        }
        return vod;
    }

    private boolean allowed(String name) {
        String s = name == null ? "" : name.toLowerCase(Locale.ROOT);
        String[] blocked = {"成人","色情","情色","AV片","博彩","赌博","赌场","澳门博彩","porn","hentai","jav","casino","betting"};
        for (String word : blocked) if (s.contains(word.toLowerCase(Locale.ROOT))) return false;
        return true;
    }

    private static JsonObject payload(JsonObject root) {
        JsonElement data = root == null ? null : root.get("data");
        return data != null && data.isJsonObject() ? data.getAsJsonObject() : (root == null ? new JsonObject() : root);
    }
    private static JsonArray array(JsonObject o, String key) {
        JsonElement e = o == null ? null : o.get(key);
        return e != null && e.isJsonArray() ? e.getAsJsonArray() : new JsonArray();
    }
    private static JsonObject object(JsonElement e) { return e != null && e.isJsonObject() ? e.getAsJsonObject() : new JsonObject(); }
    private static String value(JsonObject o, String key, String fallback) {
        if (o == null || !o.has(key) || o.get(key).isJsonNull()) return fallback;
        try { return o.get(key).getAsString(); } catch (Exception e) { return fallback; }
    }
    private static int integer(JsonObject o, String key, int fallback) {
        try { return Integer.parseInt(value(o, key, String.valueOf(fallback))); } catch (Exception e) { return fallback; }
    }
    private static String safePage(String page) {
        try { return String.valueOf(Math.max(1, Integer.parseInt(page))); } catch (Exception e) { return "1"; }
    }
    private static String enc(String s) { return Uri.encode(s == null ? "" : s); }
    private static boolean isHttp(String s) { return s.startsWith("https://") || s.startsWith("http://"); }
}
