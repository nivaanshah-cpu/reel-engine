"""Planner: turns scout outliers + learnings + topic bank into today's brief for the writer.

The writer (the daily Claude run, see ops/DAILY_RUN.md) reads this brief, picks ONE topic, and writes
the episode JSON. Explore/exploit: most days reuse what the learner says works; some days (niche
learning.explore) deliberately try an untested cluster / hook style so the page keeps learning.
"""
import datetime as dt, json, random
from .scout.ingest import recent_items, last_scout_date
from . import learn as L

HOOK_STYLES = {
    "scenario_question": "Name a daily moment + ask ('6:30 उठना है? तो कितने बजे सोए?')",
    "age_callout": "Call out the child's age first ('9 साल का बच्चा है?')",
    "myth_check": "Common belief vs the chart ('रोज़ 1 गिलास दूध काफ़ी है?')",
    "number_surprise": "Lead with the surprising number from the source",
    "mistake": "'ज़्यादातर पेरेंट्स ये गलती करते हैं' (no shaming; fix-oriented)",
}


def brief(niche, today=None):
    today = today or dt.date.today()
    rnd = random.Random(f"{niche.slug}{today}")
    items = recent_items(niche)
    good = [i for i in items if i.get("audience_signal") in (None, "parents", "mixed", "unknown")]
    good.sort(key=lambda i: (i.get("outlier") or 0, i.get("views") or 0), reverse=True)
    lrn = L.load(niche)
    used = {e.get("topic_id") for e in niche.episodes()}
    recent_eps = niche.episodes()[-10:]
    explore = rnd.random() < niche["learning"]["explore"]
    scores = lrn.get("features", {}).get("topic_cluster", {})
    trend_topics = {(i.get("topic") or "").lower() for i in good[:15]}

    def topic_score(t):
        s = scores.get(t["cluster"], {}).get("score")
        base = (rnd.random() if explore else 0) if s is None else (s if not explore else -s)
        ready = 0.0 if t.get("status", "ready") == "ready" else -0.4   # sourced topics first; source_needed ones need research
        return base + ready + (0.5 if t["cluster"] in trend_topics or t["id"] in trend_topics else 0)

    cands = sorted([t for t in niche.topics if t["id"] not in used], key=topic_score, reverse=True)[:5]
    arc_picks = arc_topics(niche, today + dt.timedelta(days=1), used)   # writer writes tomorrow's episode(s)
    arc_pick = arc_picks[0] if arc_picks else None
    n_reels = int(niche.get("reels_per_day") or 1)
    if arc_picks:
        ids = {t["id"] for t in arc_picks}
        cands = arc_picks + [t for t in cands if t["id"] not in ids][:max(4, n_reels + 3) - len(arc_picks)]
    hs = lrn.get("features", {}).get("hook_style", {})
    tried = {k for k in hs}
    hook_pick = (rnd.choice([k for k in HOOK_STYLES if k not in tried] or list(HOOK_STYLES)) if explore
                 else (max(hs, key=lambda k: hs[k]["score"]) if hs else "scenario_question"))
    tpls = niche["templates"]; ts = lrn.get("features", {}).get("template", {})
    recent_t = [e.get("template") for e in recent_eps]
    if explore or not ts:   # rotate: the template used least in the last 10 episodes
        tpl_pick = min(tpls, key=lambda t: (recent_t.count(t), tpls.index(t)))
    else:
        tpl_pick = max(tpls, key=lambda t: ts.get(t, {}).get("score", 0))
    b = {
        "niche": niche.slug, "template": tpl_pick, "date": today.isoformat(), "mode": "explore" if explore else "exploit",
        "next_episode_id": f"{(today + dt.timedelta(days=1)).isoformat()}-<slug>",
        "scout_last": last_scout_date(niche),
        "scout_top": [{k: i.get(k) for k in ("account", "url", "views", "outlier", "hook_text", "format", "topic", "audience_signal", "notes")} for i in good[:8]],
        "scout_skipped_teen": sum(1 for i in items if i.get("audience_signal") in ("teens", "kids")),
        "learnings": lrn.get("summary", "no posts measured yet"),
        "topic_candidates": cands,
        "arc_pick": arc_pick and arc_pick["id"],
        "arc_picks": [t["id"] for t in arc_picks],
        "reels_per_day": n_reels,
        "post_times_ist": niche.get("post_times_ist") or [niche["post_time_ist"]],
        "hook_style": {"pick": hook_pick, "why": HOOK_STYLES.get(hook_pick, "")},
        "recent_hooks": [e.get("hook", {}).get("voice", "") for e in recent_eps],
        "templates": niche["templates"],
    }
    hooks_md = niche.data / "HOOKS.md"
    lines = [f"# Brief for {niche.slug} — {b['date']} ({b['mode']})",
             f"Scout: last report {b['scout_last'] or 'NONE (use topic bank)'}; {len(good)} parent-audience items this week, {b['scout_skipped_teen']} teen/kid-audience skipped.",
             "", "## Outliers worth learning from (copy the mechanic, never the content)"]
    for i in b["scout_top"]:
        lines.append(f"- {i['account']} · {i['views'] or '?'} views · x{i['outlier'] or '?'} · {i['format'] or '?'} · {i['topic'] or '?'} — “{(i['hook_text'] or '')[:90]}” {i['url']}")
    if not b["scout_top"]: lines.append("- (none)")
    lines += ["", "## What our own posts say", b["learnings"] if isinstance(b["learnings"], str) else json.dumps(b["learnings"], ensure_ascii=False),
              "", "## Topic candidates (pick one; or a fresher topic the scout surfaced)"]
    if n_reels > 1:
        lines.insert(1, f"WRITE {n_reels} EPISODES for {b['next_episode_id'][:10]} (slots {', '.join(b['post_times_ist'])} IST): different cluster and format each.")
    for t in arc_picks:
        lines.append(f"- ARC ({niche['arc']['name']}): write {t['id']} for {b['next_episode_id'][:10]} unless a scout outlier is clearly better")
    for t in cands: lines.append(f"- {t['id']} [{t['cluster']}]: {t['idea']}")
    if niche.get("writing"):   # page-specific writing rules (e.g. Growth Works: simple words, one everyday comparison)
        lines += ["", "## How this page writes (follow every rule)"] + [f"- {r}" for r in niche["writing"]]
    lines += ["", f"## Template today: {tpl_pick} (page formats: {', '.join(tpls)}). Copy the newest episode of that template as the shape.",
              "", f"## Hook style today: {hook_pick} — {b['hook_style']['why']}",
              "", f"Hook library: {hooks_md.relative_to(niche.data.parent.parent) if hooks_md.exists() else 'none yet (python -m engine hooks)'}",
              "", "## Don't repeat these openings"] + [f"- {h}" for h in b["recent_hooks"] if h]
    b["text"] = "\n".join(lines)
    return b


def arc_topics(niche, day, used=()):
    """Default content arc from niche.yaml arc: {start, days: [...]}, one entry per day from start. An entry
    is a topic id, or a list of ids for pages with reels_per_day > 1. Returns the day's topics that exist in
    the bank and have no episode yet.
    With no start date (e.g. a page that hasn't gone live yet), the arc runs in order: the first listed
    topics without an episode are next, so the first week posts in the planned order whenever it starts."""
    arc = niche.get("arc") or {}
    if not arc.get("days"): return []
    if not arc.get("start"):
        n = int(niche.get("reels_per_day") or 1)
        flat = [x for d in arc["days"] for x in (d if isinstance(d, list) else [d])]
        return [t for tid in flat for t in niche.topics if t["id"] == tid and tid not in used][:n]
    i = (day - dt.date.fromisoformat(arc["start"])).days
    if not 0 <= i < len(arc["days"]): return []
    ids = arc["days"][i] if isinstance(arc["days"][i], list) else [arc["days"][i]]
    ts = [next((t for t in niche.topics if t["id"] == x), None) for x in ids]
    return [t for t in ts if t and t["id"] not in used]


def arc_topic(niche, day, used=()):
    """First of the day's arc topics (kept for callers that want one)."""
    return (arc_topics(niche, day, used) or [None])[0]


def status(niche):
    eps = niche.episodes()
    st = {}
    for e in eps: st[e.get("status", "draft")] = st.get(e.get("status", "draft"), 0) + 1
    posts = L.read_jsonl(niche.data / "posts.jsonl")
    last = posts[-1]["posted_at"][:16] if posts else "never"
    return f"{niche.slug:22} enabled={niche.get('enabled')} episodes={st} last_post={last} scout={last_scout_date(niche) or 'none'}"
