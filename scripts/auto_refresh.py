#!/usr/bin/env python3
"""Refresh approved TVBox sources without deleting existing catalog entries."""
import ipaddress
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
UA = "Youhuyan-TV-API-Refresh/2.0"


def get(url, raw=False):
    headers = {"User-Agent": UA}
    if not raw:
        headers["Accept"] = "application/vnd.github+json"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=20) as response:
        return response.read().decode("utf-8", "replace")


def safe_url(value):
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


def clean(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            low = k.lower()
            if any(x in low for x in ("cookie", "token", "password", "passwd", "authorization", "secret")):
                continue
            if isinstance(v, str) and (low in ("api", "url", "ext", "parse", "playurl", "source") or low.endswith("_url")):
                if not safe_url(v):
                    continue
            out[k] = clean(v)
        return out
    if isinstance(obj, list):
        return [clean(x) for x in obj]
    return obj


def extract(obj):
    if isinstance(obj, list):
        return {"sites": [x for x in obj if isinstance(x, dict) and ("api" in x or ("key" in x and "name" in x))]}
    if not isinstance(obj, dict):
        return {}
    aliases = {"sites": ("sites", "site", "vod"), "parses": ("parses", "parse"),
               "lives": ("lives", "live"), "rules": ("rules",)}
    result = {}
    for target, keys in aliases.items():
        for key in keys:
            value = obj.get(key)
            if isinstance(value, list):
                result[target] = [x for x in value if isinstance(x, dict)]
                break
    return result


def item_key(item):
    api = str(item.get("api", "")).strip().lower()
    return ("api", api) if api else (
        str(item.get("key", "")).strip().lower(),
        str(item.get("url", "")).strip().lower(),
        str(item.get("name", "")).strip().lower())


def main():
    cfg = json.loads((ROOT / "sources/auto-sources.json").read_text(encoding="utf-8"))
    base_path = ROOT / "tvbox.json"
    status_path = ROOT / "sources/refresh-status.json"
    base = json.loads(base_path.read_text(encoding="utf-8"))
    status = {"updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "source_files": [], "summary": {}}
    groups = ("sites", "parses", "lives", "rules")
    merged = {g: list(base.get(g, [])) if isinstance(base.get(g, []), list) else [] for g in groups}

    for src in cfg.get("sources", []):
        repo, path = src["repo"], src["path"]
        try:
            meta = json.loads(get(f"{API}/repos/{repo}"))
            license_id = (meta.get("license") or {}).get("spdx_id", "NOASSERTION")
            if license_id not in set(cfg.get("policy", {}).get("license_allowlist", [])):
                status["source_files"].append({"repo": repo, "path": path, "state": "skipped_license", "license": license_id})
                continue
            branch = meta.get("default_branch") or "main"
            payload = json.loads(get(f"{RAW}/{repo}/{branch}/{path}", raw=True))
            extracted = extract(payload)
            added = {g: 0 for g in groups}
            for group, items in extracted.items():
                for entry in items:
                    label = " ".join(str(entry.get(k, "")) for k in ("name", "key", "api"))
                    if re.search(r"成人|色情|porn|18\\+|sex|女优|肉视频|乱伦", label, re.I):
                        continue
                    item = clean(entry)
                    if group == "sites" and not safe_url(item.get("api") or item.get("url")):
                        continue
                    key = item_key(item)
                    if key in (("", "", ""), ("api", "")):
                        continue
                    if not any(item_key(old) == key for old in merged[group]):
                        merged[group].append(item)
                        added[group] += 1
            status["source_files"].append({"repo": repo, "path": path, "state": "refreshed",
                                           "license": license_id, "added": added})
        except Exception as exc:
            status["source_files"].append({"repo": repo, "path": path, "state": "error",
                                           "error": str(exc)[:180]})

    # Keep every existing entry, even when a source is temporarily unreachable.
    base.update(merged)
    base_path.write_text(json.dumps(base, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    status["summary"] = {g: len(merged[g]) for g in groups}
    status["summary"]["automatic_removal"] = False
    status["summary"]["note"] = "Refreshes allowlisted sources; never removes existing entries automatically. Reachability is not playback or 4K verification."
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
