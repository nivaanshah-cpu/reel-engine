"""Learner: which topics / hook styles / templates / visuals work for THIS page.

Score per reel (day-3 snapshot, else latest): what Instagram rewards for discovery and what we want
(parents who keep the chart): (3*shares + 3*saves + comments + 0.2*likes) / reach, plus a retention
bonus from average watch time vs duration. Scores are z-scored within the page, then averaged per
feature value with shrinkage toward 0 (prior_k), so one lucky reel doesn't decide the strategy.
Writes data/<n>/learnings.json (read by the planner) and data/<n>/LEARNINGS.md (for humans).
"""
import json, statistics
from pathlib import Path


def read_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def append_jsonl(p, rec):
    with open(p, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load(niche):
    p = niche.data / "learnings.json"
    return json.load(open(p, encoding="utf-8")) if p.exists() else {}


def raw_score(m, duration=30):
    reach = max(1, m.get("reach") or m.get("views") or 1)
    s = (3 * m.get("shares", 0) + 3 * m.get("saved", 0) + m.get("comments", 0) + 0.2 * m.get("likes", 0)) / reach * 100
    wt = m.get("ig_reels_avg_watch_time")
    if wt: s += min(1.0, (wt / 1000) / duration) * 2
    return s


def learn(niche):
    posts = {p["media_id"]: p for p in read_jsonl(niche.data / "posts.jsonl")}
    snaps = {}
    for r in read_jsonl(niche.data / "insights.jsonl"):
        cur = snaps.get(r["media_id"])
        if cur is None or abs(r["day"] - 3) < abs(cur["day"] - 3): snaps[r["media_id"]] = r
    rows = [(posts[m], raw_score(s), s) for m, s in snaps.items() if m in posts]
    out = {"n_posts": len(rows), "features": {}, "top": [], "summary": "no posts measured yet"}
    if rows:
        vals = [r[1] for r in rows]; mu = statistics.mean(vals); sd = statistics.pstdev(vals) or 1
        k = niche["learning"]["prior_k"]
        feats = {}
        for p, s, m in rows:
            z = (s - mu) / sd
            f = dict(p.get("features", {})); f["template"] = p.get("template")
            for key, v in f.items():
                feats.setdefault(key, {}).setdefault(str(v), []).append(z)
        out["features"] = {key: {v: {"n": len(zs), "score": round(sum(zs) / (len(zs) + k), 3)} for v, zs in d.items()} for key, d in feats.items()}
        rows.sort(key=lambda r: r[1], reverse=True)
        out["top"] = [{"episode": p["episode"], "score": round(s, 2), "views": m.get("views"), "saved": m.get("saved"), "shares": m.get("shares")} for p, s, m in rows[:5]]
        lines = [f"{len(rows)} reels measured."]
        for key, d in out["features"].items():
            best = sorted(d.items(), key=lambda kv: kv[1]["score"], reverse=True)
            lines.append(f"{key}: best {best[0][0]} ({best[0][1]['score']:+.2f}, n={best[0][1]['n']})" + (f", worst {best[-1][0]} ({best[-1][1]['score']:+.2f})" if len(best) > 1 else ""))
        out["summary"] = "\n".join(lines)
    json.dump(out, open(niche.data / "learnings.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = ["# What's working on this page", "", "_Auto-written by `python -m engine learn`. Score = saves+shares+comments per reach, plus watch time._", "", out["summary"]]
    if out["top"]:
        md += ["", "## Top reels"] + [f"- {t['episode']}: score {t['score']}, views {t['views']}, saves {t['saved']}, shares {t['shares']}" for t in out["top"]]
    (niche.data / "LEARNINGS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return out
