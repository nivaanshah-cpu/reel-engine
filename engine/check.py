"""Fact + compliance gate. Every reel must pass before it can be built for approval.

Checks: template schema, every number/claim backed by a sourced fact (url + quote), banned claims
(global + brand + niche), Kazoom disclosure, length, hashtag count, and sameness vs recent episodes.
"""
import difflib, re
import requests
from . import templates, BUILD, HARD_MAX_S
import json
from .voice import spoken

SKIP_KEYS = {"facts", "_path", "features", "source_signal", "visual", "status", "id", "niche", "template", "assets"}


def texts(obj, path=""):
    """Yield (path, text) for every human-facing string in an episode."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in SKIP_KEYS:
                yield from texts(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from texts(v, f"{path}[{i}]")


def _mtime(p):
    import os
    try: return os.path.getmtime(p)
    except Exception: return 0


def est_seconds(text, lang):
    # rough speaking rate; Kokoro Hindi ~13 chars/s, English ~15 chars/s
    return len(spoken(text)) / (13.0 if lang != "en" else 15.0)


def check(ep, niche, online=False):
    errors, warns = [], []
    rules = niche.rules()
    tpl = templates.get(ep.get("template"))
    if not tpl:
        return [f"unknown template {ep.get('template')!r}"], []
    errors += tpl.validate(ep)

    # --- facts ---
    facts = {f.get("id"): f for f in ep.get("facts", [])}
    for fid, f in facts.items():
        for k in ("claim", "source", "url", "quote"):
            if not f.get(k):
                errors.append(f"fact {fid}: missing {k}")
        if any("TODO" in str(f.get(k, "")) for k in ("claim", "source", "url", "quote")):
            errors.append(f"fact {fid}: still has a TODO (paste the verbatim quote from the source)")
        if f.get("url") and not str(f["url"]).startswith("http"):
            errors.append(f"fact {fid}: url must be a link")
        if online and f.get("url"):
            try:
                r = requests.get(f["url"], timeout=15, headers={"User-Agent": "Mozilla/5.0 reel-engine fact-check"})
                if r.status_code >= 400:
                    warns.append(f"fact {fid}: source returned HTTP {r.status_code} (check by hand)")
            except Exception as e:  # network-restricted envs
                warns.append(f"fact {fid}: could not open source ({type(e).__name__})")
    for ref in tpl.fact_refs(ep):
        if ref not in facts:
            errors.append(f"references fact {ref!r} that is not in facts[]")

    # --- claim rules ---
    all_text = list(texts(ep))
    for where, t in all_text:
        for r in rules.get("banned", []):
            if re.search(r["pattern"], t, re.I):
                errors.append(f"banned ({r['why']}): {where}: {t[:80]!r}")
        for r in rules.get("warn", []):
            if r.get("scope") == "reel" and (where.startswith(("caption", "facts")) or re.search(r"\.fact(\[|$)", where)):   # on-screen + voice only
                continue
            if re.search(r["pattern"], t, re.I) and not r["why"].startswith("number") :
                warns.append(f"{r['why']}: {where}: {t[:60]!r}")
    emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    for where, t in all_text:
        if not where.startswith("caption") and emoji.search(t):
            errors.append(f"emoji in on-screen/voice text (fonts can't draw it): {where}")
    if tpl.numbers_need_facts:
        for where, t in tpl.number_lines(ep):
            if re.search(r"\d", t) and not tpl.line_fact(ep, where):
                errors.append(f"number without a fact id: {where}: {t[:60]!r}")

    # --- brand / disclosure ---
    brand = ep.get("brand", {})
    mentions = any(re.search(r"kazoom", t, re.I) for _, t in all_text)
    if mentions and not brand.get("mentions_kazoom"):
        errors.append("Kazoom is mentioned but brand.mentions_kazoom is false")
    if brand.get("mentions_kazoom"):
        if not brand.get("on_screen_disclosure"):
            errors.append("Kazoom shown: add brand.on_screen_disclosure (ASCI, on screen for >=1/3 of the reel)")
        cap = ep.get("caption", {}).get("text", "")
        if not re.search(r"#ad\b|#kazoompartner|paid partnership|by kazoom", cap, re.I):
            errors.append("Kazoom shown: caption needs a disclosure (e.g. '#ad · by Kazoom')")
        allowed = [c.lower() for c in rules.get("kazoom_allowed_claims", [])]
        for c in brand.get("claims", []):
            if c.lower() not in allowed:
                errors.append(f"Kazoom claim not word-for-word from the allowed list: {c!r}")

    # --- length / format ---
    lang = niche.get("language", "hi")
    secs = sum(est_seconds(t, lang) for t in tpl.voice_lines(ep)) + 3
    tl_path = BUILD / niche.slug / str(ep.get("id")) / "timeline.json"
    if tl_path.exists() and tl_path.stat().st_mtime >= max(_mtime(ep.get("_path")), 0):
        secs, how = json.load(open(tl_path, encoding="utf-8"))["duration"], "rendered voice"   # real length beats the estimate
    else:
        how = "estimate"
    if secs >= HARD_MAX_S:
        errors.append(f"reel is {secs:.1f}s ({how}); every reel must be under {HARD_MAX_S:.0f}s. Cut lines or a scene")
    elif secs > min(niche["max_duration_s"], HARD_MAX_S):
        errors.append(f"script too long: ~{secs:.0f}s ({how}; this page's max is {niche['max_duration_s']}s)")
    if niche["max_duration_s"] >= HARD_MAX_S:
        errors.append(f"niche max_duration_s is {niche['max_duration_s']}; it must be under {HARD_MAX_S:.0f}")
    hook_s = est_seconds(tpl.hook_voice(ep), lang)
    if hook_s > 4.5:
        warns.append(f"hook voice ~{hook_s:.1f}s; aim for <= 3.5s")
    cap = ep.get("caption", {})
    if len(cap.get("text", "")) > 2000:
        errors.append("caption over 2000 chars")
    nh = len(cap.get("hashtags", []))
    if not 3 <= nh <= 6:
        warns.append(f"{nh} hashtags; Instagram now treats 3-5 as topic labels")

    # --- sameness vs recent episodes ---
    recent = [e for e in niche.episodes() if e.get("id") != ep.get("id")][-21:]
    for e in recent:
        if e.get("topic_id") and e.get("topic_id") == ep.get("topic_id"):
            errors.append(f"topic {ep['topic_id']} was already used in {e['id']}")
        a, b = tpl.hook_voice(ep), templates.get(e.get("template")).hook_voice(e) if templates.get(e.get("template")) else ""
        if b and difflib.SequenceMatcher(None, a, b).ratio() > 0.75:
            warns.append(f"hook is very close to {e['id']}: vary the opening")
    return errors, warns
