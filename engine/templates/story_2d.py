"""story_2d: short 2D family scene (parent + kid) that lands one practical lesson, in the style of
cartoon parenting reels. Characters/backgrounds come from a pluggable scene renderer
(niche visuals.scene_renderer, default engine.visuals.toon2d, fallback engine.visuals.puppet).
This template adds: hook text on the opening scene, burned captions, the lesson card and save ask.

Episode fields:
  hook    {lines[], highlight, voice?}          voice optional (narrator); else the first line is the hook
  scenes  [{id, bg, time?, camera?, characters: [{who, pose, pos, expr?, look?}],
            lines: [{speaker, text, voice?}]}]  voice = spoken form if different from text
  lesson  {text, voice, fact?, chip?}           optional; narrator, shown as a card over the last scene
  outro   {save, comment, voice, speaker?}      optional; speaker can be a character (e.g. the kid asks viewers to comment)
  voices  {<speaker>: {kokoro: {voice, speed}, pitch}}   optional per-episode voice overrides
  bottom_captions: false                        skip our captions everywhere (e.g. all scenes use top captions)
Scene extras (toon2d): style "minimal" / bg "stage_*" | "sky_bright", props [...] (engine/visuals/toon2d_props.py,
nutrient workers + bone site in toon2d_workers.py), captions "top" with per-line caption (Roman Hinglish) + highlight [words].
Facts: a line, scene or prop can carry "fact": "<id>" (or a list); numbers in lines/stat/big props need one
(or "number_ok": "<why>" for numbers that are not claims, like "aapka 9 saal ka bachcha").
A niche can set visuals.scene_defaults (e.g. {bg: stage_dark, captions: top, caption_y: 430}).
Scene lines may carry pose/expr; characters may carry expr/look (see engine/visuals/toon2d.py).
"""
import importlib, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from .base import W, H, SAFE, clamp, prog, ease_out, back_out, wrap, stroked, paste, shadow_card, Captions
from .common import Theme, draw_hook, save_button, chip, basic_hook_checks

numbers_need_facts = True


def validate(ep):
    e = basic_hook_checks(ep) if ep.get("hook", {}).get("voice") else []
    sc = ep.get("scenes", [])
    if not 1 <= len(sc) <= 6: e.append("1-6 scenes")
    for i, s in enumerate(sc):
        if not s.get("lines"): e.append(f"scene {i}: needs lines")
        whos = {c["who"] for c in s.get("characters", [])}
        for l in s.get("lines", []):
            if l.get("speaker") not in whos | {"narrator"}: e.append(f"scene {i}: speaker {l.get('speaker')!r} not in characters")
    if ep.get("lesson") and not ep["lesson"].get("text"): e.append("lesson needs text")
    return e


def voice_script(ep, pause):
    s = []
    if ep.get("hook", {}).get("voice"):
        s.append({"key": "hook", "text": ep["hook"]["voice"], "speaker": "narrator", "pause": pause["after_hook"]})
    for i, sc in enumerate(ep["scenes"]):
        for j, l in enumerate(sc["lines"]):
            s.append({"key": f"s{i}l{j}", "text": l.get("voice") or l["text"], "speaker": l["speaker"], "pause": pause["between"]})
        s[-1]["pause"] = pause["between"] + 0.25
    if ep.get("lesson"):
        s.append({"key": "lesson", "text": ep["lesson"]["voice"], "speaker": "narrator", "pause": pause["between"]})
    if ep.get("outro", {}).get("voice"):
        s.append({"key": "outro", "text": ep["outro"]["voice"], "speaker": ep["outro"].get("speaker", "narrator"), "pause": pause["end"]})
    else:
        s[-1]["pause"] = pause["end"]
    return s


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice") or (ep.get("scenes") or [{}])[0].get("lines", [{}])[0].get("text", "")
def _facts_of(x):
    f = x.get("fact") or x.get("facts") or []
    return [f] if isinstance(f, str) else list(f)


def fact_refs(ep):
    """Fact ids used by the lesson, by scene lines ("fact": id or [ids]) and by props (e.g. a stat or source tag)."""
    out = _facts_of(ep.get("lesson", {}))
    for sc in ep.get("scenes", []):
        out += _facts_of(sc)
        for l in sc.get("lines", []): out += _facts_of(l)
        for p in sc.get("props", []): out += _facts_of(p)
    return list(dict.fromkeys(out))


def number_lines(ep):
    """Every spoken/shown text that may carry a number: lesson, scene lines (+ captions) and number props."""
    yield "lesson", ep.get("lesson", {}).get("text", "") + " " + ep.get("lesson", {}).get("voice", "")
    for i, sc in enumerate(ep.get("scenes", [])):
        for j, l in enumerate(sc.get("lines", [])):
            yield f"scenes[{i}].lines[{j}]", " ".join(l.get(k, "") for k in ("text", "voice", "caption"))
        for k, p in enumerate(sc.get("props", [])):
            if p.get("type") in ("stat", "big"):
                yield f"scenes[{i}].props[{k}]", f"{p.get('value', '')} {p.get('text', '')}"


def line_fact(ep, where):
    """A number is backed if its line/prop, or the scene it sits in, names a fact."""
    if where == "lesson": return ep.get("lesson", {}).get("fact")
    import re
    m = re.match(r"scenes\[(\d+)\]\.(lines|props)\[(\d+)\]", where)
    if not m: return None
    sc = ep["scenes"][int(m.group(1))]; item = sc[m.group(2)][int(m.group(3))]
    if item.get("number_ok"): return item["number_ok"]   # e.g. "age callout, not a claim"
    return (_facts_of(item) or _facts_of(sc) or [None])[0]


def scene_windows(ep, tl):
    """[(scene, t0, t1, lines_relative)] covering the whole reel."""
    seg = {l["key"]: l for l in tl["lines"]}; out = []
    n = len(ep["scenes"])
    starts = [0.0] + [seg[f"s{i}l0"]["t0"] - 0.1 for i in range(1, n)] + [tl["duration"]]
    for i, sc in enumerate(ep["scenes"]):
        a, b = starts[i], starts[i + 1]
        rel = []
        for j, l in enumerate(sc["lines"]):
            s = seg[f"s{i}l{j}"]
            rel.append({"speaker": l["speaker"], "text": l["text"], **{k: l[k] for k in ("pose", "expr", "caption", "highlight", "no_caption") if k in l}, "t0": round(s["t0"] - a, 3), "t1": round(s["t1"] - a, 3),
                        "words": [{"w": w["w"], "t0": round(w["t0"] - a, 3), "t1": round(w["t1"] - a, 3)} for w in s["words"]]})
        out.append((sc, a, b, rel))
    return out


def scene_renderer(niche):
    """niche visuals.scene_renderer, else toon2d (needs skia-python), else the simple puppet."""
    for mod in [niche["visuals"].get("scene_renderer"), "engine.visuals.toon2d", "engine.visuals.puppet"]:
        if not mod: continue
        try: return importlib.import_module(mod)
        except ImportError as e:
            print(f"WARNING: scene renderer {mod} unavailable ({e}); trying the next one. "
                  "toon2d needs: pip install skia-python && apt install libegl1 libgl1")


def build_background(ep, niche, tl, work):
    r = scene_renderer(niche); assets = niche.dir / "assets"; parts = []
    defaults = niche["visuals"].get("scene_defaults") or {}   # e.g. bg, captions "top", caption_y per page
    events = []
    for i, (sc, a, b, rel) in enumerate(scene_windows(ep, tl)):
        sc = {**defaults, **sc, "_index": i}
        tag = (niche.get("format") or {}).get("page_tag")   # small always-on page tag (e.g. GROWTH WORKS)
        if tag and not any(p.get("type") == "brand_tag" for p in sc.get("props") or []):
            sc["props"] = list(sc.get("props") or []) + [{"type": "brand_tag", **tag}]
        out = work / f"scene_{i}.mp4"
        r.render(sc, rel, b - a, str(out), str(assets), size=(W, H)); parts.append(out)
        ev = Path(str(out) + ".events.json")   # sound cues from the scene renderer (toon2d), made absolute
        if ev.exists():
            events += [{**e, "t": round(e["t"] + a, 3)} for e in json.loads(ev.read_text())]
    (work / "events.json").write_text(json.dumps(events))
    lst = work / "scenes.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    bg = work / "background.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-crf", "16",
                    "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", str(bg)], check=True)
    return bg, [f"2D scenes: {r.__name__}"]


class Renderer:
    def __init__(self, ep, niche, tl, background):
        self.ep, self.n, self.tl, self.bg = ep, niche, tl, background
        self.th = Theme(niche); self.seg = {l["key"]: l for l in tl["lines"]}
        self.hook_end = (self.seg.get("hook") or self.seg["s0l0"])["t1"] + 0.2
        # scenes with "captions": "top" get the renderer's word-by-word top captions instead of ours
        dflt = niche["visuals"].get("scene_defaults") or {}
        top = [f"s{i}l{j}" for i, sc in enumerate(ep["scenes"]) if sc.get("captions", dflt.get("captions")) == "top" for j in range(len(sc["lines"]))]
        if ep.get("bottom_captions") is False: top = [l["key"] for l in tl["lines"]]
        self.caps = Captions(tl, self.th.cap, self.th.P["highlight"], niche["captions"]["max_chars"], y=SAFE["bottom"] - 165,
                             skip_keys=["hook", "lesson", "outro"] + top)

    def frame(self, t, cover=False):
        im = self.bg(t); th = self.th; ep = self.ep
        if cover or t < self.hook_end + 0.4:
            out_p = 0 if cover else clamp((t - self.hook_end) / 0.4)
            if ep.get("hook", {}).get("lines"):
                draw_hook(im, th, ep["hook"], self.seg.get("hook"), t, cover, y0=330, out_p=out_p)
        les, o = self.seg.get("lesson"), self.seg.get("outro")
        p = prog(t, les["t0"] - 0.15, 0.4) if les else 0
        if p > 0:
            f = th.f("display", 62); lines = wrap(ep["lesson"]["text"], f, 820); hgt = 90 + 82 * len(lines)
            card, pad = shadow_card(900, hgt, 36, th.P["card"] + (255,))
            d = ImageDraw.Draw(card)
            for k, ln in enumerate(lines): d.text((pad + 450, pad + 45 + 41 + k * 82), ln, font=f, fill=th.P["ink"], anchor="mm")
            ch = chip(th, ep["lesson"].get("chip", "सीख"))
            paste(im, card, (W - card.width) / 2, 520 - pad + 60 * (1 - ease_out(p)), clamp(p * 2), 0.9 + 0.1 * back_out(p))
            paste(im, ch, (W - ch.width) / 2, 470 + 60 * (1 - ease_out(p)), clamp(p * 2))
        q = prog(t, o["t0"] - 0.1, 0.4) if o else 0
        if q > 0:
            paste(im, save_button(th, ep["outro"].get("save", "सेव करें"), ep["outro"].get("comment", ""), t - o["t0"]), 0, 1050, clamp(q * 2))
        if not cover: self.caps.draw(im, t)
        return im.convert("RGB")

    def cover(self): return self.frame(0.6, cover=True)
