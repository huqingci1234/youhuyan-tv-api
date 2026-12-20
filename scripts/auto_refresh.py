#!/usr/bin/env python3
"""License-aware TVBox JSON refresh. Runs in GitHub Actions; never treats HTTP reachability as playback proof."""
import json, os, re, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlparse
ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
HEADERS = {"Accept":"application/vnd.github+json","User-Agent":"Youhuyan-TV-API-Refresh/1.0"}
ALLOW = set(json.loads((ROOT/"sources/auto-sources.json").read_text())["policy"]["license_allowlist"])
def get(url, raw=False):
    h = {"User-Agent":HEADERS["User-Agent"]}
    if not raw:
        h.update(HEADERS)
    req = Request(url, headers=h)
    with urlopen(req, timeout=18) as r:
        return r.read().decode("utf-8", "replace")
def safe_url(value):
    if not isinstance(value,str): return False
    p=urlparse(value)
    host=(p.hostname or "").lower()
    if p.scheme not in ("http","https") or not host: return False
    if host in ("localhost","localhost.localdomain") or host.endswith(".local"): return False
    if host.startswith(("127.","10.","192.168.")) or host=="::1" or host.startswith("169.254."): return False
    return True
def walk_config(obj):
    if isinstance(obj,dict):
        out={}
        for k,v in obj.items():
            lk=k.lower()
            if any(x in lk for x in ("cookie","token","password","passwd","authorization","secret")): continue
            if isinstance(v,str) and (lk in ("api","url","ext","parse","playurl","source") or lk.endswith("_url")):
                if not safe_url(v): continue
            out[k]=walk_config(v)
        return out
    if isinstance(obj,list): return [walk_config(x) for x in obj]
    return obj
def extract(obj):
    if isinstance(obj,list):
        # Only accept clearly typed TVBox records, not arbitrary scraped URL lists.
        return {"sites":[x for x in obj if isinstance(x,dict) and ("api" in x or "key" in x and "name" in x)]}
    if not isinstance(obj,dict): return {}
    result={}
    aliases={"sites":("sites","site","vod"),"parses":("parses","parse"),"lives":("lives","live"),"rules":("rules","rules")}
    for target,keys in aliases.items():
        for key in keys:
            val=obj.get(key)
            if isinstance(val,list):
                result[target]=[x for x in val if isinstance(x,dict)]
                break
    return result
def dedupe_key(x):
    api=str(x.get("api","")).strip().lower()
    if api: return ("api",api)
    return (str(x.get("key","")).strip().lower(), str(x.get("url","")).strip().lower(), str(x.get("name","")).strip().lower())
def probe(url):
    try:
        test_url=url + ("&" if "?" in url else "?") + "ac=list"
        req=Request(test_url,headers={"User-Agent":HEADERS["User-Agent"]})
        with urlopen(req,timeout=12) as r:
            body=r.read(12000).decode("utf-8","replace")
            if not (200 <= r.status < 400): return (False,r.status)
            try:
                payload=json.loads(body)
                if isinstance(payload,dict) and any(k in payload for k in ("list","data","code","msg","success")): return (True,r.status)
                if isinstance(payload,list): return (True,r.status)
                return (False,r.status)
            except Exception:
                return (False,r.status)
    except HTTPError as e: return (False,e.code)
    except Exception: return (False,0)
def main():
    source_cfg=json.loads((ROOT/"sources/auto-sources.json").read_text())
    # Discover recently pushed public TVBox repositories; license checks still apply below.
    since=(datetime.now(timezone.utc)-timedelta(days=14)).date().isoformat()
    known={(x["repo"],x["path"]) for x in source_cfg["sources"]}
    try:
        found=json.loads(get(f"{API}/search/repositories?q=tvbox+in:name+fork:false+pushed:>={since}&sort=updated&order=desc&per_page=20"))
        names={"tvbox.json","api.json","box.json","sites.json","config.json","4kapi.json","tvbox_config.json"}
        for repo_item in found.get("items",[])[:12]:
            full=repo_item.get("full_name","")
            if not full or full=="huqingci1234/youhuyan-tv-api": continue
            branch=repo_item.get("default_branch","main")
            try:
                tree=json.loads(get(f"{API}/repos/{full}/git/trees/{branch}?recursive=1"))
                paths=[x.get("path","") for x in tree.get("tree",[]) if x.get("type")=="blob" and x.get("path","").split("/")[-1].lower() in names and not any(bad in x.get("path","").lower() for bad in ("adult","18+","porn","色情","福利"))]
                for path in paths[:3]:
                    if (full,path) not in known:
                        source_cfg["sources"].append({"repo":full,"path":path,"discovered":"recent GitHub repository search"})
                        known.add((full,path))
            except Exception:
                continue
    except Exception as e:
        print("recent repository discovery skipped:",str(e)[:160])
    base=json.loads((ROOT/"tvbox.json").read_text())
    status_path=ROOT/"sources/refresh-status.json"
    old=json.loads(status_path.read_text()) if status_path.exists() else {"checks":{}}
    merged={k:list(base.get(k,[])) if isinstance(base.get(k,[]),list) else [] for k in ("sites","parses","lives","rules")}
    status={"updated_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"source_files":[],"checks":{},"summary":{}}
    repo_meta={}
    for item in source_cfg["sources"]:
        repo,path=item["repo"],item["path"]
        try:
            if repo not in repo_meta:
                meta=json.loads(get(f"{API}/repos/{repo}"))
                lic=(meta.get("license") or {}).get("spdx_id","NOASSERTION")
                repo_meta[repo]={"license":lic,"default_branch":meta.get("default_branch","main")}
            info=repo_meta[repo]
            if info["license"] not in ALLOW:
                status["source_files"].append({"repo":repo,"path":path,"state":"skipped_license","license":info["license"]})
                continue
            raw_url=f'{RAW}/{repo}/{info["default_branch"]}/{path}'
            payload=json.loads(get(raw_url,raw=True))
            extracted=extract(payload)
            count=0
            for group,items in extracted.items():
                for entry in items:
                    if re.search(r"成人|色情|porn|18\\+|sex|女优|肉视频|乱伦",str(entry.get("name",""))+" "+str(entry.get("key",""))+" "+str(entry.get("api","")),re.I): continue
                    clean=walk_config(entry)
                    api=clean.get("api") or clean.get("url")
                    if group=="sites" and not safe_url(api): continue
                    key=dedupe_key(clean)
                    if key==("","","",""): continue
                    if not any(dedupe_key(x)==key for x in merged[group]):
                        merged[group].append(clean); count+=1
            status["source_files"].append({"repo":repo,"path":path,"state":"imported" if count else "valid_no_new_entries","license":info["license"],"added":count})
        except Exception as e:
            status["source_files"].append({"repo":repo,"path":path,"state":"error","error":str(e)[:180]})
    # Three consecutive failed probes are required before removal; transient failures are retained.
    kept=[]
    for site in merged["sites"]:
        url=site.get("api") or site.get("url")
        if not safe_url(url): continue
        key=site.get("key") or site.get("name") or url
        ok,code=probe(url)
        previous=old.get("checks",{}).get(key,{})
        failures=0 if ok else int(previous.get("failures",0))+1
        status["checks"][key]={"url":url,"http_status":code,"reachable":ok,"failures":failures,"last_checked":status["updated_at"]}
        if failures < 3: kept.append(site)
    removed=len(merged["sites"])-len(kept)
    merged["sites"]=kept
    # Stable structure, no fabricated sources. Preserve other existing root fields.
    base.update(merged)
    (ROOT/"tvbox.json").write_text(json.dumps(base,ensure_ascii=False,indent=2)+"\n")
    status["summary"]={"sites":len(merged["sites"]),"parses":len(merged["parses"]),"lives":len(merged["lives"]),"rules":len(merged["rules"]),"removed_after_3_failures":removed,"note":"HTTP reachability only; does not prove a playable stream or 4K resolution."}
    status_path.write_text(json.dumps(status,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(status["summary"],ensure_ascii=False))
if __name__=="__main__": main()
