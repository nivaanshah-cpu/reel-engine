"""Automated scouting through the official Instagram Graph API (no browser, runs in GitHub Actions).

business_discovery returns another Business/Creator account's recent media with like_count,
comments_count and view_count, so we can compute outliers for every account in watch.yaml.
Needs: this page's IG professional account linked to a Facebook Page, a token with
instagram_basic + instagram_manage_insights + pages_read_engagement (docs/SETUP.md).
Personal (non-business) accounts and age-gated accounts are not returned; the browser scout covers those.
"""
import datetime as dt, json, statistics
import requests

from ..meta_api import GRAPH
FIELDS = "caption,media_product_type,permalink,timestamp,like_count,comments_count,view_count"


def run(niche, limit=25):
    uid, tok = niche.secret("IG_USER_ID"), niche.secret("IG_TOKEN")
    if not (uid and tok):
        return "skipped (no IG_USER_ID/IG_TOKEN secret for this page)"
    items, errors = [], []
    for acc in niche.watch.get("accounts", []):
        h = acc["handle"]
        q = f"business_discovery.username({h}){{followers_count,media.limit({limit}){{{FIELDS}}}}}"
        r = requests.get(f"{GRAPH}/{uid}", params={"fields": q, "access_token": tok}, timeout=60)
        if r.status_code != 200:
            errors.append(f"{h}: {r.json().get('error', {}).get('message', r.status_code)}"); continue
        bd = r.json()["business_discovery"]
        media = [m for m in bd.get("media", {}).get("data", []) if m.get("media_product_type") == "REELS"]
        views = [m.get("view_count") for m in media if m.get("view_count")]
        med = statistics.median(views) if views else None
        for m in media:
            cap = (m.get("caption") or "").strip()
            items.append({"id": m["id"], "account": h, "url": m.get("permalink"), "posted": m.get("timestamp", "")[:10],
                          "views": m.get("view_count"), "likes": m.get("like_count"), "comments": m.get("comments_count"),
                          "account_median_views": med, "followers": bd.get("followers_count"),
                          "hook_text": cap.split("\n")[0][:140], "format": None, "topic": None,
                          "audience_signal": "unknown", "notes": "graph api; format/topic to be tagged by the planner"})
    today = dt.date.today().isoformat()
    rep = {"date": today, "source": "graph", "niche": niche.slug, "items": items, "errors": errors, "trends": []}
    json.dump(rep, open(niche.data / "scout" / f"{today}-graph.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return f"{len(items)} reels from {len(niche.watch.get('accounts', []))} accounts, {len(errors)} errors"
