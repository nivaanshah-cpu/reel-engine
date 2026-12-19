"""Hook library: every hook the scouts have seen, tagged by pattern, ranked by outlier score.
Writes data/<n>/HOOKS.md (read by the writer and by you) and returns a short digest for the phone."""
import json, re, statistics
from .ingest import recent_items

PATTERNS = [
    ("age_callout", r"\b\d{1,2}\s?(साल|year|yr|yo)\b|साल का|साल की|year.?old"),
    ("question", r"\?|क्या|कितन|कब|कैसे|क्यों|kya|kitna|kaise|why|how|what"),
    ("number_list", r"^\s*\d+\s|\b\d+\s?(चीज़|तरीके|things|ways|tips|foods|signs)"),
    ("myth", r"myth|मिथ|सच|झूठ|truth|actually|really"),
    ("mistake", r"mistake|गलती|गलत|never|कभी मत|stop"),
    ("pov", r"\bpov\b"),
    ("comparison", r"\bvs\b|बनाम|या फिर|instead|की जगह"),
    ("by_age", r"उम्र|by age|age.?wise|उम्र के हिसाब"),
]


def tag(hook):
    h = (hook or "").lower()
    return [name for name, rx in PATTERNS if re.search(rx, h, re.I)] or ["statement"]


def build(niche, days=30):
    items = [i for i in recent_items(niche, days) if i.get("hook_text")]
    for i in items: i["patterns"] = tag(i["hook_text"])
    by = {}
    for i in items:
        if i.get("audience_signal") in ("teens", "kids"): continue
        for p in i["patterns"]: by.setdefault(p, []).append(i.get("outlier") or 0)
    ranking = sorted(((p, statistics.mean(v), len(v)) for p, v in by.items()), key=lambda x: x[1], reverse=True)
    top = sorted(items, key=lambda i: (i.get("outlier") or 0, i.get("views") or 0), reverse=True)
    md = [f"# Hook library — {niche.slug}", "", f"_Last {days} days of scouting, {len(items)} hooks. Copy the shape, never the words._", "",
          "## Patterns by average outlier score (parent-audience reels)", ""]
    md += [f"- **{p}**: x{s:.1f} avg over {n} reels" for p, s, n in ranking] or ["- (no data yet)"]
    md += ["", "## Top hooks", ""]
    for i in top[:25]:
        md.append(f"- x{i.get('outlier') or '?'} · {i.get('views') or '?'} views · {i['account']} · {i.get('format') or '?'} · "
                  f"{', '.join(i['patterns'])} · {i.get('audience_signal') or '?'} — “{i['hook_text'][:120]}”")
    teen = [i for i in items if i.get("audience_signal") in ("teens", "kids")]
    if teen:
        md += ["", "## Reached teens/kids, not parents (avoid these hook shapes)", ""] + [f"- {i['account']}: “{i['hook_text'][:100]}”" for i in teen[:10]]
    (niche.data / "HOOKS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    best = ", ".join(f"{p} x{s:.1f}" for p, s, _ in ranking[:3]) or "no data yet"
    return f"{len(items)} hooks; best patterns: {best}"
