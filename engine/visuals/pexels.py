"""Pexels stock video (free licence, attribution appreciated). Needs PEXELS_API_KEY.
Uses episode visual.queries; skips clips this page already used (data/<n>/used_media.json)."""
import json, os
from pathlib import Path
import requests
from .. import ROOT

API = "https://api.pexels.com/videos/search"


def fetch(ep, niche, tl, work):
    key = os.environ.get("PEXELS_API_KEY") or niche.secret("PEXELS_API_KEY")
    queries = ep.get("visual", {}).get("queries", [])
    if not key or not queries: return None
    used_p = niche.data / "used_media.json"
    used = set(json.load(open(used_p))) if used_p.exists() else set()
    cache = ROOT / "cache/pexels"; cache.mkdir(parents=True, exist_ok=True)
    want = min(len(queries), max(3, len(tl["lines"]) - 1))
    media, credits, picked = [], [], []
    for q in queries:
        if len(media) >= want: break
        r = requests.get(API, params={"query": q, "orientation": "portrait", "size": "medium", "per_page": 15},
                         headers={"Authorization": key}, timeout=30)
        if r.status_code != 200: continue
        for v in r.json().get("videos", []):
            vid = f"pexels:{v['id']}"
            if vid in used or vid in picked or v.get("duration", 0) < 4: continue
            files = [f for f in v["video_files"] if f.get("height") and f["height"] >= 1280 and f.get("file_type") == "video/mp4"]
            if not files: continue
            f = min(files, key=lambda f: abs(f["height"] - 1920))
            p = cache / f"{v['id']}_{f['height']}.mp4"
            if not p.exists():
                with requests.get(f["link"], stream=True, timeout=120) as s:
                    s.raise_for_status(); p.write_bytes(s.content)
            media.append(str(p)); picked.append(vid)
            credits.append(f"Video by {v['user']['name']} on Pexels: {v['url']}")
            break
    if not media: return None
    json.dump(sorted(used | set(picked)), open(used_p, "w"), indent=0)
    return media, credits
