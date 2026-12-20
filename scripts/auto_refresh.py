#!/usr/bin/env python3
"""Conservative TVBox catalog maintenance.

This job intentionally does not scrape arbitrary repositories or import generic
CMS catalogs. A source may enter 4k.json only after an operator verifies that
its returned media stream is genuinely 3840x2160 or 3840x1610.
"""
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default

def main():
    tvbox_path = ROOT / "tvbox.json"
    fourk_path = ROOT / "4k.json"
    status_path = ROOT / "sources/refresh-status.json"

    tvbox = read_json(tvbox_path, {})
    fourk = read_json(fourk_path, {"version": 1, "criteria": {}, "sources": []})
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # No automatic source imports and no false "healthy/playable" claims.
    status = {
        "updated_at": stamp,
        "mode": "curated_4k_only",
        "automatic_import": False,
        "summary": {
            "legacy_sites_preserved": len(tvbox.get("sites", [])),
            "legacy_parses_preserved": len(tvbox.get("parses", [])),
            "legacy_lives_preserved": len(tvbox.get("lives", [])),
            "legacy_rules_preserved": len(tvbox.get("rules", [])),
            "verified_4k_sources": len(fourk.get("sources", [])),
            "required_resolutions": ["3840x2160", "3840x1610"],
        },
        "note": "HTTP reachability or a 4K label is not proof. Only add a source after search, detail, playback and actual stream-resolution verification."
    }
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status["summary"], ensure_ascii=False))

if __name__ == "__main__":
    main()
