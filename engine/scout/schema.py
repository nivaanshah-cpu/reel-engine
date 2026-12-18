"""Scout report contract. Any scout (laptop browser task, Graph API job, a human) writes this shape to
data/<niche>/scout/YYYY-MM-DD[-source].json. The planner only reads this format.

{
  "date": "2026-12-19", "source": "browser" | "graph" | "manual", "niche": "<slug>",
  "items": [{
     "id": "<shortcode or media id>", "account": "handle", "url": "https://www.instagram.com/reel/...",
     "posted": "2026-12-17", "views": 864000, "likes": 21000, "comments": 640,
     "account_median_views": 40000,                  # optional; computed if the scout saw the grid
     "hook_text": "first on-screen line / first spoken line",
     "format": "chart | text_over_broll | talking_head | skit | animation | carousel | other",
     "topic": "sleep", "language": "hi | en | hinglish | mr | ...",
     "audience_signal": "parents | teens | kids | mixed | unknown",   # read from top comments
     "cta": "Comment SAVE / link in bio / none", "notes": "why it works / what to copy (mechanic, not content)"
  }],
  "trends": [{"topic": "...", "evidence": ["<item id>", ...], "note": "..."}]
}
"""
FORMATS = {"chart", "text_over_broll", "talking_head", "skit", "animation", "carousel", "other"}
AUDIENCE = {"parents", "teens", "kids", "mixed", "unknown"}


def validate(rep):
    errs = []
    for k in ("date", "source", "items"):
        if k not in rep: errs.append(f"missing {k}")
    for i, it in enumerate(rep.get("items", [])):
        for k in ("id", "account", "url"):
            if not it.get(k): errs.append(f"item {i}: missing {k}")
        if it.get("format") and it["format"] not in FORMATS: errs.append(f"item {i}: format {it['format']!r} not in {sorted(FORMATS)}")
        if it.get("audience_signal") and it["audience_signal"] not in AUDIENCE: errs.append(f"item {i}: audience_signal invalid")
        if it.get("views") is not None and not isinstance(it["views"], (int, float)): errs.append(f"item {i}: views must be a number")
    return errs
