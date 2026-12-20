#!/usr/bin/env python3
"""Refresh approved public TVBox configs; import VOD API sites only."""
import ipaddress
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
UA = "Youhuyan-TV-API-Refresh/3.0"
ALLOWED_HOSTS = {"raw.githubusercontent.com"}
EXCLUDE = re.compile(r"直播|网盘|云盘|夸克|阿里云|百度网盘|UC网盘|音乐|听书|有声|体育|EPG|电视台|成人|色情|情色|伦理片|AV片|成人视频|成人影院|福利姬|国产自拍|无码|有码|porn|hentai|jav\b|uncensored|erotic|sex\s*film|淫水机|黄\s*av|老色逼|色逼|澳门博彩|博彩|赌博|赌场|娱乐城|葡京|威尼斯人|金沙赌场|六合彩|赌球|博彩网|casino|betting|\bbet\b|gambling|slot\s*game", re.I)


def get(url):
    p = urlparse(url)
    if p.scheme != "https" or p.hostname not in ALLOWED_HOSTS or p.username or p.password:
        raise ValueError("source URL is not an approved HTTPS raw GitHub host")
    req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def safe_api(value):
    if not isinstance(value, str) or any(ord(c) < 32 for c in value):
        return False
    try:
        p = urlparse(value)
        host = (p.hostname or "").lower().rstrip(".")
        _ = p.port
        if p.scheme not in ("http", "https") or not host or p.username or p.password:
            return False
        if host == "localhost" or host.endswith((".localhost", ".local")):
            return False
        try:
            if not ipaddress.ip_address(host).is_global:
                return False
        except ValueError:
            pass
        return True
    except (ValueError, UnicodeError):
        return False


def site_identity(site):
    return str(site.get("api", "")).strip().lower()


def main():
    cfg = json.loads((ROOT / "sources/auto-sources.json").read_text(encoding="utf-8"))
    base_path = ROOT / "tvbox.json"
    status_path = ROOT / "sources/refresh-status.json"
    base = json.loads(base_path.read_text(encoding="utf-8"))
    existing = base.get("sites", [])
    if not isinstance(existing, list):
        existing = []
    merged = list(existing)
    seen_api = {site_identity(x) for x in merged if isinstance(x, dict) and site_identity(x)}
    seen_keys = {str(x.get("key", "")).strip() for x in merged if isinstance(x, dict)}
    report = {
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mode": "vod_only",
        "sources": [],
        "summary": {}
    }

    for src in cfg.get("sources", []):
        result = {"id": src.get("id"), "name": src.get("name"), "url": src.get("url")}
        try:
            payload = json.loads(get(src["url"]))
            sites = payload.get("sites", []) if isinstance(payload, dict) else []
            if not isinstance(sites, list):
                raise ValueError("JSON has no sites array")
            added = 0
            skipped_type = 0
            skipped_filter = 0
            skipped_invalid = 0
            for raw in sites:
                if not isinstance(raw, dict):
                    continue
                # Direct CMS/API endpoints only. type 3 spiders depend on the
                # upstream root spider/JAR and cannot safely be transplanted.
                if str(raw.get("type", "")) not in ("0", "1"):
                    skipped_type += 1
                    continue
                label = " ".join(str(raw.get(k, "")) for k in ("name", "key", "api"))
                if EXCLUDE.search(label):
                    skipped_filter += 1
                    continue
                api = raw.get("api") or raw.get("url")
                if not safe_api(api):
                    skipped_invalid += 1
                    continue
                identity = api.strip().lower()
                if identity in seen_api:
                    continue
                key = str(raw.get("key") or src.get("id") or "vod").strip()
                if key in seen_keys:
                    key = f"{key}_{src.get('id', 'upstream')}"
                    suffix = 2
                    while key in seen_keys:
                        key = f"{raw.get('key', 'vod')}_{src.get('id', 'upstream')}_{suffix}"
                        suffix += 1
                item = {
                    "key": key,
                    "name": (("4K候选｜" + str(raw.get("name") or key)) if src.get("id") == "4k_candidates" else str(raw.get("name") or key)),
                    "type": int(raw.get("type", 1)),
                    "api": api,
                    "searchable": int(raw.get("searchable", 1) or 1),
                    "quickSearch": int(raw.get("quickSearch", 1) or 1),
                    "filterable": int(raw.get("filterable", 1) or 1),
                    "changeable": int(raw.get("changeable", 1) or 1)
                }
                merged.append(item)
                seen_api.add(identity)
                seen_keys.add(key)
                added += 1
            result.update({
                "state": "refreshed",
                "upstream_sites": len(sites),
                "added_vod_sites": added,
                "skipped_spider_or_other_types": skipped_type,
                "skipped_live_cloud_music_or_excluded": skipped_filter,
                "skipped_invalid_api": skipped_invalid
            })
        except Exception as exc:
            result.update({"state": "error", "error": str(exc)[:200]})
        report["sources"].append(result)

    # Keep this subscription VOD-only: do not publish live-TV entries.
    base.pop("lives", None)
    base["sites"] = merged
    base_path.write_text(json.dumps(base, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report["summary"] = {
        "vod_sites_total": len(merged),
        "vod_sites_added_this_run": sum(x.get("added_vod_sites", 0) for x in report["sources"]),
        "automatic_removal": False,
        "live_section_removed": True,
        "note": "Only direct VOD API sites (type 0/1) are imported. Live-TV entries are omitted; spider/JAR, parser, and cloud-drive entries are never imported. Existing VOD entries are retained."
    }
    status_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
