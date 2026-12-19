"""Pull per-reel metrics (Graph API media insights) into data/<n>/insights.jsonl.
Snapshots at ~1, 3 and 7 days after posting, so the learner compares like with like."""
import datetime as dt
from . import meta_api
from .learn import read_jsonl, append_jsonl

METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
SNAP_DAYS = (1, 3, 7)


def pull(niche):
    tok = niche.secret("IG_TOKEN")
    if not tok: return "skipped (no token)"
    posts = read_jsonl(niche.data / "posts.jsonl")
    have = {(r["media_id"], r["day"]) for r in read_jsonl(niche.data / "insights.jsonl")}
    now = dt.datetime.now(dt.timezone.utc); n = 0
    for p in posts:
        age = (now - dt.datetime.fromisoformat(p["posted_at"])).total_seconds() / 86400
        for d in SNAP_DAYS:
            if age >= d and (p["media_id"], d) not in have and age < d + 3:
                vals = {}
                for m in METRICS:  # one by one: a metric Meta has retired must not sink the rest
                    try:
                        js = meta_api.get(f"{p['media_id']}/insights", tok, metric=m)
                        vals[m] = js["data"][0]["values"][0]["value"]
                    except Exception:
                        pass
                append_jsonl(niche.data / "insights.jsonl", {"media_id": p["media_id"], "episode": p["episode"], "day": d,
                                                            "at": now.isoformat(), **vals})
                n += 1
    return f"{n} new snapshots"
