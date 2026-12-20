#!/usr/bin/env python3
"""License-aware TVBox JSON refresh; HTTP checks are not playback verification."""
import ipaddress, json, os, re, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "Youhuyan-TV-API-Refresh/1.0"}
ALLOW = set(json.loads((ROOT / "sources/auto-sources.json").read_text())["policy"]["license_allowlist"])


def get(url, raw=False):
    headers = {"User-Agent": HEADERS["User-Agent"]}
    if not raw:
        headers.update(HEADERS)
    req = Request(url, headers=headers)
    with urlopen(req, timeout=18) as response:
        return response.read().decode("utf-8", "replace")


def safe_url(value):
    """Allow public HTTP(S) endpoints only; reject credentials and non-public IP literals."""
    if not isinstance(value, str) or any(ord(char) < 32 for char in value):
        return False
    try:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        # Accessing .port also validates malformed port values.
        _ = parsed.port
        if parsed.scheme not in ("http", "https") or not host:
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        if host == "localhost" or host.endswith((".localhost", ".local")):
            return False
        try:
            address = ipaddress.ip_address(host)
            if not address.is_global:
                return False
        except ValueError:
            # Hostname: no DNS resolution is performed here.
            pass
        return True
    except (ValueError, UnicodeError):
        return False


def walk_config(obj):
    if isinstance(obj, dict):
        cleaned = {}
        for key, value in obj.items():
            lower_key = key.lower()
            if any(word in lower_key for word in ("cookie", "token", "password", "passwd", "authorization", "secret")):
                continue
            if isinstance(value, str) and (
                lower_key in ("api", "url", "ext", "parse", "playurl", "source") or lower_key.endswith("_url")
            ):
                if not safe_url(value):
                    continue
            cleaned[key] = walk_config(value)
        return cleaned
    if isinstance(obj, list):
        return [walk_config(item) for item in obj]
    return obj


def extract(obj):
    if isinstance(obj, list):
        return {"sites": [item for item in obj if isinstance(item, dict) and ("api" in item or ("key" in item and "name" in item))]}
    if not isinstance(obj, dict):
        return {}
    result = {}
    aliases = {"sites": ("sites", "site", "vod"), "parses": ("parses", "parse"), "lives": ("lives", "live"), "rules": ("rules",)}
    for target, keys in aliases.items():
        for key in keys:
            value = obj.get(key)
            if isinstance(value, list):
                result[target] = [item for item in value if isinstance(item, dict)]
                break
    return result


def dedupe_key(item):
    api = str(item.get("api", "")).strip().lower()
    if api:
        return ("api", api)
    return (
        str(item.get("key", "")).strip().lower(),
        str(item.get("url", "")).strip().lower(),
        str(item.get("name", "")).strip().lower(),
    )


def probe(url):
    """Check a public API's HTTP/JSON response only, never infer stream playback or resolution."""
    try:
        test_url = url + ("&" if "?" in url else "?") + "ac=list"
        request = Request(test_url, headers={"User-Agent": HEADERS["User-Agent"]})
        with urlopen(request, timeout=12) as response:
            body = response.read(12000).decode("utf-8", "replace")
            if not (200 <= response.status < 400):
                return False, response.status
            try:
                payload = json.loads(body)
                if isinstance(payload, dict) and any(key in payload for key in ("list", "data", "code", "msg", "success")):
                    return True, response.status
                if isinstance(payload, list):
                    return True, response.status
                return False, response.status
            except (TypeError, ValueError):
                return False, response.status
    except HTTPError as error:
        return False, error.code
    except Exception:
        return False, 0


def main():
    source_cfg = json.loads((ROOT / "sources/auto-sources.json").read_text())
    since = (datetime.now(timezone.utc) - timedelta(days=14)).date().isoformat()
    known = {(item["repo"], item["path"]) for item in source_cfg["sources"]}
    try:
        found = json.loads(get(f"{API}/search/repositories?q=tvbox+in:name+fork:false+pushed:>={since}&sort=updated&order=desc&per_page=20"))
        names = {"tvbox.json", "api.json", "box.json", "sites.json", "config.json", "4kapi.json", "tvbox_config.json"}
        for repo_item in found.get("items", [])[:12]:
            full_name = repo_item.get("full_name", "")
            if not full_name or full_name == "huqingci1234/youhuyan-tv-api":
                continue
            branch = repo_item.get("default_branch", "main")
            try:
                tree = json.loads(get(f"{API}/repos/{full_name}/git/trees/{branch}?recursive=1"))
                paths = [
                    entry.get("path", "")
                    for entry in tree.get("tree", [])
                    if entry.get("type") == "blob"
                    and entry.get("path", "").split("/")[-1].lower() in names
                    and not any(term in entry.get("path", "").lower() for term in ("adult", "18+", "porn", "色情", "福利"))
                ]
                for path in paths[:3]:
                    if (full_name, path) not in known:
                        source_cfg["sources"].append({"repo": full_name, "path": path, "discovered": "recent GitHub repository search"})
                        known.add((full_name, path))
            except Exception:
                continue
    except Exception as error:
        print("recent repository discovery skipped:", str(error)[:160])

    base = json.loads((ROOT / "tvbox.json").read_text())
    status_path = ROOT / "sources/refresh-status.json"
    old = json.loads(status_path.read_text()) if status_path.exists() else {"checks": {}}
    merged = {key: list(base.get(key, [])) if isinstance(base.get(key, []), list) else [] for key in ("sites", "parses", "lives", "rules")}
    status = {"updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source_files": [], "checks": {}, "summary": {}}
    repo_meta = {}

    for source in source_cfg["sources"]:
        repo, path = source["repo"], source["path"]
        try:
            if repo not in repo_meta:
                metadata = json.loads(get(f"{API}/repos/{repo}"))
                license_id = (metadata.get("license") or {}).get("spdx_id", "NOASSERTION")
                repo_meta[repo] = {"license": license_id, "default_branch": metadata.get("default_branch", "main")}
            info = repo_meta[repo]
            if info["license"] not in ALLOW:
                status["source_files"].append({"repo": repo, "path": path, "state": "skipped_license", "license": info["license"]})
                continue

            raw_url = f'{RAW}/{repo}/{info["default_branch"]}/{path}'
            payload = json.loads(get(raw_url, raw=True))
            extracted = extract(payload)
            count = 0
            for group, items in extracted.items():
                for entry in items:
                    searchable = " ".join(str(entry.get(key, "")) for key in ("name", "key", "api"))
                    if re.search(r"成人|色情|porn|18\+|sex|女优|肉视频|乱伦", searchable, re.I):
                        continue
                    cleaned = walk_config(entry)
                    api_url = cleaned.get("api") or cleaned.get("url")
                    if group == "sites" and not safe_url(api_url):
                        continue
                    key = dedupe_key(cleaned)
                    if key == ("", "", ""):
                        continue
                    if not any(dedupe_key(existing) == key for existing in merged[group]):
                        merged[group].append(cleaned)
                        count += 1
            status["source_files"].append({
                "repo": repo, "path": path,
                "state": "imported" if count else "valid_no_new_entries",
                "license": info["license"], "added": count,
            })
        except Exception as error:
            status["source_files"].append({"repo": repo, "path": path, "state": "error", "error": str(error)[:180]})

    # Keep a source until three consecutive HTTP/JSON API checks fail.
    kept = []
    for site in merged["sites"]:
        url = site.get("api") or site.get("url")
        if not safe_url(url):
            continue
        key = site.get("key") or site.get("name") or url
        ok, code = probe(url)
        previous = old.get("checks", {}).get(key, {})
        failures = 0 if ok else int(previous.get("failures", 0)) + 1
        status["checks"][key] = {
            "url": url,
            "check_type": "http_json_api_response",
            "http_status": code,
            "reachable": ok,
            "failures": failures,
            "last_checked": status["updated_at"],
        }
        if failures < 3:
            kept.append(site)

    removed = len(merged["sites"]) - len(kept)
    merged["sites"] = kept
    base.update(merged)
    (ROOT / "tvbox.json").write_text(json.dumps(base, ensure_ascii=False, indent=2) + "\n")
    status["summary"] = {
        "sites": len(merged["sites"]),
        "parses": len(merged["parses"]),
        "lives": len(merged["lives"]),
        "rules": len(merged["rules"]),
        "removed_after_3_failures": removed,
        "note": "HTTP/JSON API response check only; it does not prove playable video, content authorization, or 4K resolution.",
    }
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(status["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
