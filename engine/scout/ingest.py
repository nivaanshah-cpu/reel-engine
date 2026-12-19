"""Store + score scout reports. Outlier score = views / account's typical views (median)."""
import json, statistics, datetime as dt
from pathlib import Path
from .schema import validate


def ingest(niche, path):
    rep = json.load(open(path, encoding="utf-8"))
    errs = validate(rep)
    if errs: raise SystemExit("invalid scout report:\n  " + "\n  ".join(errs))
    rep["niche"] = niche.slug
    out = niche.data / "scout" / f"{rep['date']}-{rep['source']}.json"
    json.dump(rep, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return f"stored {len(rep['items'])} items -> {out}"


def recent_items(niche, days=7):
    cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    items, seen = [], set()
    for p in sorted((niche.data / "scout").glob("*.json"), reverse=True):
        if p.name[:10] < cutoff: continue
        rep = json.load(open(p, encoding="utf-8"))
        for it in rep.get("items", []):
            if it["id"] in seen: continue
            seen.add(it["id"]); it["_report"] = p.name; items.append(it)
    # account medians from whatever we saw if the scout did not give them
    by_acc = {}
    for it in items:
        if it.get("views"): by_acc.setdefault(it["account"], []).append(it["views"])
    for it in items:
        med = it.get("account_median_views") or (statistics.median(by_acc[it["account"]]) if len(by_acc.get(it["account"], [])) >= 3 else None)
        it["outlier"] = round(it["views"] / med, 2) if it.get("views") and med else None
    return items


def last_scout_date(niche):
    ps = sorted((niche.data / "scout").glob("*.json"))
    return ps[-1].name[:10] if ps else None
