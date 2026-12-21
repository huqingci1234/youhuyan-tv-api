#!/usr/bin/env python3
"""Conservative CMS API detector for public VOD sources.

Only probes URLs explicitly listed in a local JSON file. It does not crawl
arbitrary domains, follow redirects to private networks, execute JavaScript,
or attempt authentication bypasses.
"""
import argparse
import concurrent.futures
import ipaddress
import json
import socket
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

UA = "Youhuyan-SourceProbe/0.1 (+https://github.com/huqingci1234/youhuyan-tv-api)"
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT = 12

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def public_http_url(value):
    p = urlparse(value)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("只允许不带账号密码的 HTTP/HTTPS 地址")
    host = p.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local")):
        raise ValueError("拒绝本机或局域网地址")
    try:
        infos = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
        if not infos:
            raise ValueError("域名无法解析")
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                raise ValueError("拒绝解析到非公网 IP 的地址")
    except socket.gaierror as exc:
        raise ValueError("域名解析失败") from exc
    return p

def list_url(api):
    p = public_http_url(api)
    query = dict(parse_qsl(p.query, keep_blank_values=True))
    query.setdefault("ac", "list")
    return urlunparse((p.scheme, p.netloc, p.path, p.params, urlencode(query), ""))

def extract_shape(obj):
    if not isinstance(obj, dict):
        return None
    data = obj.get("data")
    candidates = [obj]
    if isinstance(data, dict):
        candidates.insert(0, data)
    for node in candidates:
        items = node.get("list")
        classes = node.get("class")
        if isinstance(items, list) or isinstance(classes, list):
            return {
                "has_list": isinstance(items, list),
                "list_count": len(items) if isinstance(items, list) else 0,
                "has_class": isinstance(classes, list),
                "class_count": len(classes) if isinstance(classes, list) else 0,
                "pagecount": node.get("pagecount", obj.get("pagecount"))
            }
    return None

def probe(site):
    name = str(site.get("name") or site.get("key") or "未命名")
    api = site.get("api") or site.get("url") or ""
    result = {"name": name, "key": site.get("key"), "api": api, "type": site.get("type")}
    if not isinstance(api, str) or not api.startswith(("http://", "https://")):
        result.update(status="skipped", reason="非直接 HTTP API（可能依赖专用 Spider/JAR）")
        return result
    try:
        target = list_url(api)
        req = Request(target, headers={"User-Agent": UA, "Accept": "application/json"})
        opener = build_opener(NoRedirect())
        started = time.monotonic()
        try:
            with opener.open(req, timeout=TIMEOUT) as response:
                code = response.status
                content_type = response.headers.get("Content-Type", "")
                body = response.read(MAX_BYTES + 1)
        except HTTPError as exc:
            code = exc.code
            content_type = exc.headers.get("Content-Type", "")
            body = exc.read(MAX_BYTES + 1)
        elapsed = round((time.monotonic() - started) * 1000)
        if len(body) > MAX_BYTES:
            result.update(status="inconclusive", reason="响应超过 2 MiB 上限", http_status=code)
            return result
        text = body.decode("utf-8-sig", "replace").strip()
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            result.update(status="not_cms_json", http_status=code, content_type=content_type,
                          elapsed_ms=elapsed, reason="响应不是有效 JSON")
            return result
        shape = extract_shape(payload)
        if shape:
            result.update(status="cms_candidate", http_status=code, content_type=content_type,
                          elapsed_ms=elapsed, probe_url=target, detected=shape,
                          verification="仅确认列表结构；尚未验证搜索、详情和播放")
        else:
            result.update(status="unknown_json", http_status=code, content_type=content_type,
                          elapsed_ms=elapsed, probe_url=target, reason="JSON 未匹配常见 CMS 列表结构")
        return result
    except Exception as exc:
        result.update(status="error", reason=str(exc)[:240])
        return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="TVBox/Moyu JSON 文件")
    parser.add_argument("--output", default="collector/reports/probe-report.json")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0, help="仅测试前 N 个来源")
    args = parser.parse_args()
    source = json.loads(Path(args.input).read_text(encoding="utf-8"))
    sites = source.get("sites", []) if isinstance(source, dict) else []
    sites = [x for x in sites if isinstance(x, dict)]
    if args.limit:
        sites = sites[:max(0, args.limit)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(args.workers, 5))) as pool:
        results = list(pool.map(probe, sites))
    counts = {}
    for item in results:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "input": args.input,
        "tested": len(results),
        "summary": counts,
        "policy": "仅探测显式配置的公网 HTTP API；不执行站点脚本、不绕过登录、不把候选源自动发布为可用源。",
        "results": results
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"tested": len(results), "summary": counts, "output": str(out)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
