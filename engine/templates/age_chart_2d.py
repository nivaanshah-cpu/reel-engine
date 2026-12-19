"""age_chart_2d: "<topic> by age" chart reel told by a 2D cartoon family (Hindi-first).

Flow (20-35 s):
  1. cold open (optional, 1-2 lines): a tiny everyday moment between the kid and the parent, in the room
  2. hook: the parent turns to the viewer and asks the question; big hook text pops in
  3. chart: the camera settles on the parent (head and shoulders, lower third) who reads out the chart;
     a chart sheet pinned above fills row by row in sync with the voice
  4. one practical tip, then save + "comment your child's age"

Everything visible is drawn in code: characters/backgrounds from engine/visuals/toon2d.py, cards here.
No stock footage, no real children.

Episode fields:
  scene      {bg, presenter: mummy|papa|<cast>, kid: pari|chhotu|<cast>|null, kid_pose?, presenter_pose?}
  cold_open  [{speaker, text, voice?, pose?, expr?}]   0-2 lines, speakers = presenter/kid
  hook       {chip, lines[], highlight, voice}         spoken by the presenter
  chart      {title, columns[3], rows[{cells[3], voice, fact}], footnote?}
  beats      [{kind: tip, text, voice, fact?}]         0-1
  outro      {save, comment, voice}
  source_line, handle?
"""
import math, subprocess
from PIL import Image, ImageDraw, ImageFilter
from .base import W, H, SAFE, clamp, prog, ease_out, ease_in_out, back_out, font, tw, wrap, stroked, paste, Captions
from .common import Theme, hook_line, basic_hook_checks
from . import age_chart as _ac
from .story_2d import scene_renderer

numbers_need_facts = True
fact_refs = _ac.fact_refs
number_lines = _ac.number_lines
line_fact = _ac.line_fact


# ---------------- script-side API ----------------
def _sc(ep):
    s = {"bg": "living_room_evening", "presenter": "mummy", "kid": "pari"}; s.update(ep.get("scene") or {}); return s


def validate(ep):
    e = []
    for k in ("hook", "chart", "outro", "caption", "facts"):
        if k not in ep: e.append(f"missing {k}")
    if e: return e
    e += basic_hook_checks(ep)
    c = ep["chart"]; rows = c.get("rows", [])
    if len(c.get("columns", [])) != 3: e.append("chart.columns must have 3 entries")
    if not 2 <= len(rows) <= 5: e.append("chart needs 2-5 rows")
    for i, r in enumerate(rows):
        if len(r.get("cells", [])) != 3: e.append(f"row {i}: needs 3 cells")
        if not r.get("voice"): e.append(f"row {i}: needs voice")
    sc = _sc(ep); who = {sc["presenter"], sc.get("kid")}
    co = ep.get("cold_open", [])
    if len(co) > 2: e.append("cold_open: max 2 lines (the hook must land by ~3 s)")
    for i, l in enumerate(co):
        if l.get("speaker") not in who: e.append(f"cold_open[{i}]: speaker must be the presenter or the kid")
    if len(ep.get("beats", [])) > 1: e.append("max 1 tip after the chart")
    return e


def voice_script(ep, pause):
    sc = _sc(ep); p = sc["presenter"]; s = []
    for i, l in enumerate(ep.get("cold_open", [])):
        s.append({"key": f"co{i}", "text": l.get("voice") or l["text"], "speaker": l["speaker"], "pause": 0.2})
    s.append({"key": "hook", "text": ep["hook"]["voice"], "speaker": p, "pause": pause["after_hook"]})
    for i, r in enumerate(ep["chart"]["rows"]):
        s.append({"key": f"row{i}", "text": r["voice"], "speaker": p, "pause": pause["between"]})
    for i, b in enumerate(ep.get("beats", [])):
        s.append({"key": f"beat{i}", "text": b["voice"], "speaker": p, "pause": pause["between"] + 0.15})
    s.append({"key": "outro", "text": ep["outro"]["voice"], "speaker": p, "pause": pause["end"]})
    return s


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")


# ---------------- 2D scenes ----------------
def _rel(tl, keys, a, ep, extra=None):
    out = []
    for l in tl["lines"]:
        if l["key"] not in keys: continue
        d = {"speaker": l["speaker"], "text": l["text"], "t0": round(l["t0"] - a, 3), "t1": round(l["t1"] - a, 3),
             "words": [{"w": w["w"], "t0": round(w["t0"] - a, 3), "t1": round(w["t1"] - a, 3)} for w in l["words"]]}
        d.update((extra or {}).get(l["key"], {})); out.append(d)
    return out


def scene_plan(ep, tl):
    """Two shots: the room (cold open + hook) and the presenter close-up under the chart."""
    sc = _sc(ep); p, kid = sc["presenter"], sc.get("kid")
    seg = {l["key"]: l for l in tl["lines"]}
    cut = seg["row0"]["t0"] - 0.45
    extra = {f"co{i}": {k: l[k] for k in ("pose", "expr") if k in l} for i, l in enumerate(ep.get("cold_open", []))}
    extra["hook"] = {"pose": sc.get("hook_pose", "talking"), "expr": sc.get("hook_expr", "neutral")}
    chars = [{"who": p, "pose": sc.get("presenter_pose", "idle"), "pos": "right" if kid else "center"}]
    if kid:
        chars.insert(0, {"who": kid, "pose": sc.get("kid_pose", "idle"), "pos": "left", "expr": sc.get("kid_expr")})
    a_keys = [k for k in seg if k.startswith("co")] + ["hook"]
    shot_a = ({"id": "room", "bg": sc["bg"], "camera": "push_in", "characters": chars}, 0.0, cut, _rel(tl, a_keys, 0.0, ep, extra))
    b_keys = [k for k in seg if k.startswith(("row", "beat"))] + ["outro"]
    extra_b = {k: {"pose": "talking"} for k in b_keys}
    if ep.get("beats"): extra_b["beat0"] = {"pose": "pointing", "expr": "happy"}
    extra_b["outro"] = {"pose": "happy", "expr": "happy"}
    shot_b = ({"id": "chart", "bg": sc["bg"], "camera": f"low_{p}", "zoom": sc.get("zoom", 1.6), "head_y": sc.get("head_y", 0.76),
               "characters": [{"who": p, "pose": "talking", "pos": "center", "look": "camera"}]},
              cut, tl["duration"], _rel(tl, b_keys, cut, ep, extra_b))
    return [shot_a, shot_b]


def build_background(ep, niche, tl, work):
    r = scene_renderer(niche); assets = niche.dir / "assets"; parts = []
    for i, (sc, a, b, rel) in enumerate(scene_plan(ep, tl)):
        out = work / f"scene_{i}.mp4"
        r.render(sc, rel, b - a, str(out), str(assets), size=(W, H)); parts.append(out)
    lst = work / "scenes.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    bg = work / "background.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-crf", "16",
                    "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", str(bg)], check=True)
    return bg, [f"2D scenes: {r.__name__}"]


# ---------------- renderer ----------------
class Renderer:
    def __init__(self, ep, niche, tl, background):
        self.ep, self.n, self.tl, self.bg = ep, niche, tl, background
        self.th = Theme(niche); P = self.P = self.th.P
        self.seg = {l["key"]: l for l in tl["lines"]}
        self.cut = self.seg["row0"]["t0"] - 0.45
        self.hook_end = self.seg["hook"]["t1"] + 0.2
        self.f_title = self.th.f("display", 64); self.f_head = self.th.f("bold", 36)
        self.f_cell = self.th.f("bold", 50); self.f_cell_b = self.th.f("display", 54)
        self.f_small = self.th.f("body", 27); self.f_tip = self.th.f("bold", 44)
        self.f_bubble = self.th.f("bold", 52); self.f_note = self.th.f("bold", 38)
        # captions only for the room shot (the chart is the caption afterwards)
        skip = list(self.seg)  # bubbles, hook text and the chart carry the words; set captions_2d: true to burn captions too
        if niche.get("captions_2d"): skip = [k for k in self.seg if not k.startswith("co")]
        self.caps = Captions(tl, self.th.cap, P["highlight"], niche["captions"]["max_chars"], y=SAFE["bottom"] - 165, skip_keys=skip)
        self._layout()

    def _layout(self):
        c = self.ep["chart"]; n = len(c["rows"])
        self.cw = 900; self.cx = (W - self.cw) // 2 - 20
        self.th_h, self.hh = 104, 76
        self.rh = 112 if n <= 4 else 96
        foot = 48 if c.get("footnote") else 0
        self.ch = self.th_h + self.hh + self.rh * n + foot + 64
        self.card_y = 300
        self.colw = [int(self.cw * r) for r in (0.30, 0.31, 0.39)]
        self.colx = [0, self.colw[0], self.colw[0] + self.colw[1]]

    # --- chart sheet: cream paper with tape, coloured title band ---
    def _sheet(self, t):
        P, c = self.P, self.ep["chart"]
        if not hasattr(self, "_base"):
            pad = 50; w, h = self.cw, self.ch
            im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle((pad + 6, pad + 18, pad + w + 6, pad + h + 18), 26, fill=(40, 20, 10, 120))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((pad, pad, pad + w, pad + h), 26, fill=P["card"])
            d.rounded_rectangle((pad, pad, pad + w, pad + self.th_h + 26), 26, fill=P["accent"])
            d.rectangle((pad, pad + self.th_h, pad + w, pad + self.th_h + 26), fill=P["card"])
            stroked(d, (pad + w / 2, pad + self.th_h / 2 + 4), c.get("title", ""), self.f_title, (255, 255, 255), 0, anchor="mm")
            y = pad + self.th_h
            d.rectangle((pad, y, pad + w, y + self.hh), fill=P["header"])
            for j, col in enumerate(c["columns"]):
                d.text((pad + self.colx[j] + self.colw[j] / 2, y + self.hh / 2 + 2), col, font=self.f_head, fill=(255, 255, 255), anchor="mm")
            for k, tx in enumerate((pad + 110, pad + w - 110)):  # washi tape
                tape = Image.new("RGBA", (150, 50), P["tape"] + (215,))
                tape = tape.rotate(-8 if k == 0 else 7, Image.BICUBIC, expand=True)
                im.alpha_composite(tape, (int(tx - tape.width / 2), pad - 28))
            self._base = (im, pad)
        im, pad = self._base[0].copy(), self._base[1]
        d = ImageDraw.Draw(im)
        rows = c["rows"]; y0 = pad + self.th_h + self.hh
        active = None
        for i in range(len(rows)):
            s = self.seg[f"row{i}"]
            if s["t0"] - 0.1 <= t < s["t1"] + 0.2: active = i
        for i, r in enumerate(rows):
            ry = y0 + i * self.rh
            if i > 0: d.line((pad + 26, ry, pad + self.cw - 26, ry), fill=P["rule"], width=2)
            s = self.seg[f"row{i}"]; p = ease_out(prog(t, s["t0"] - 0.12, 0.35))
            if p <= 0: continue
            if i == active:
                d.rounded_rectangle((pad + 10, ry + 7, pad + self.cw - 10, ry + self.rh - 7), 20, fill=P["row_active"])
            lay = Image.new("RGBA", (self.cw, self.rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            for j, cell in enumerate(r["cells"]):
                f = (self.f_cell_b, self.f_cell_b, self.f_note)[j]
                col = (P["ink"], P["accent"], P["muted"])[j]
                lines = wrap(cell, f, self.colw[j] - 24)
                if len(lines) > 1:
                    f = self.th.f("bold", 36); lines = wrap(cell, f, self.colw[j] - 20)
                lh = f.size * 1.15; yy = self.rh / 2 - lh * (len(lines) - 1) / 2
                for k, ln in enumerate(lines):
                    ld.text((self.colx[j] + self.colw[j] / 2, yy + k * lh), ln, font=f, fill=col, anchor="mm")
            paste(im, lay, pad + 50 * (1 - p), ry, clamp(p * 1.6))
        fy = y0 + len(rows) * self.rh
        if c.get("footnote"):
            d.text((pad + 34, fy + 12), c["footnote"], font=self.f_small, fill=P["muted"]); fy += 48
        d.line((pad + 26, fy + 6, pad + self.cw - 26, fy + 6), fill=P["rule"], width=2)
        d.text((pad + 34, fy + 18), self.ep.get("source_line", ""), font=self.f_small, fill=P["muted"])
        handle = self.ep.get("handle") or self.n.get("handle", "")
        d.text((pad + self.cw - 34, fy + 18), handle, font=self.f_small, fill=P["muted"], anchor="ra")
        return im, pad

    def _chip(self, txt):
        f = self.th.chip; w = int(tw(f, txt)) + 64
        im = Image.new("RGBA", (w, 74), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, 72), 36, fill=self.P["header"])
        d.text((w / 2, 37), txt, font=f, fill=(255, 255, 255), anchor="mm")
        return im

    def _bubble(self, text, left):
        """Speech bubble for cold-open lines (comic style, white with dark outline)."""
        f = self.f_bubble; lines = wrap(text, f, 620)
        w = int(max(tw(f, l) for l in lines)) + 80; h = 40 + 70 * len(lines)
        im = Image.new("RGBA", (w + 20, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 6, w + 6, h + 6), 40, fill=(255, 255, 255), outline=(30, 30, 30), width=5)
        tx = 70 if left else w - 70
        d.polygon([(tx - 26, h + 2), (tx + 26, h + 2), (tx + (-30 if left else 30), h + 50)], fill=(255, 255, 255), outline=(30, 30, 30))
        d.line((tx - 23, h + 3, tx + 23, h + 3), fill=(255, 255, 255), width=8)
        for k, ln in enumerate(lines):
            d.text((6 + w / 2, 6 + 20 + 35 + k * 70), ln, font=f, fill=(25, 25, 25), anchor="mm")
        return im

    def _tip(self, text):
        f = self.f_tip; lines = wrap(text, f, 760)
        hgt = 56 + len(lines) * 62
        im = Image.new("RGBA", (960, hgt + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 24, 940, hgt + 18), 22, fill=(0, 0, 0, 110))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
        d.rounded_rectangle((20, 10, 940, hgt), 22, fill=self.P["highlight"])
        cy = 10 + hgt / 2 - 4
        d.ellipse((58, cy - 30, 118, cy + 30), fill=self.P["accent"])
        d.text((88, cy + 2), "!", font=self.th.f("display", 50), fill=(255, 255, 255), anchor="mm")
        for k, ln in enumerate(lines):
            d.text((140, 34 + k * 62), ln, font=f, fill=(20, 20, 20))
        return im

    def _outro(self, dt):
        o = self.ep["outro"]; im = Image.new("RGBA", (W, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        f = self.th.f("display", 58); s = o.get("save", "सेव करें")
        bw = int(tw(f, s)) + 160; bx = (W - bw) / 2
        pulse = 1 + 0.04 * math.sin(max(0, dt) * 7) * (dt > 0.4)
        btn = Image.new("RGBA", (bw, 108), (0, 0, 0, 0)); bd = ImageDraw.Draw(btn)
        bd.rounded_rectangle((0, 0, bw - 1, 106), 53, fill=self.P["header"])
        bx0 = 46; bd.polygon([(bx0, 28), (bx0 + 40, 28), (bx0 + 40, 84), (bx0 + 20, 68), (bx0, 84)], fill=self.P["highlight"])
        bd.text((bx0 + 64, 53), s, font=f, fill=(255, 255, 255), anchor="lm")
        paste(im, btn, bx, 10, 1, pulse)
        return im

    def _ask(self, text):
        f = self.th.f("bold", 48); w = int(tw(f, text)) + 90
        im = Image.new("RGBA", (w, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, 96), 48, fill=(255, 255, 255), outline=self.P["header"], width=5)
        d.text((w / 2, 50), text, font=f, fill=self.P["ink"], anchor="mm")
        return im

    # --- frame ---
    def frame(self, t, cover=False):
        im = self.bg(t); P, ep = self.P, self.ep
        sc = _sc(ep)
        # cold open speech bubbles
        if not cover:
            for i, l in enumerate(ep.get("cold_open", [])):
                s = self.seg[f"co{i}"]; p = prog(t, s["t0"] - 0.1, 0.25); q = prog(t, s["t1"] + 0.15, 0.2)
                if p > 0 and q < 1:
                    left = l["speaker"] == sc.get("kid")
                    b = self._bubble(l["text"], left)
                    x = 90 if left else W - b.width - 150
                    paste(im, b, x, 560, clamp(p * 2) * (1 - q), 0.7 + 0.3 * back_out(p))
        # hook
        hs = self.seg["hook"]
        if cover or (hs["t0"] - 0.2 <= t < self.cut + 0.1):
            out_p = 0 if cover else ease_in_out(prog(t, self.cut - 0.3, 0.35))
            ch = self._chip(ep["hook"].get("chip", ""))
            paste(im, ch, (W - ch.width) / 2, 250, 1 - out_p)
            hw = hs["words"]; n = len(ep["hook"]["lines"])
            for i, line in enumerate(ep["hook"]["lines"]):
                t_in = 0 if cover else (hw[min(len(hw) - 1, int(i * len(hw) / n))]["t0"] - 0.12 if hw else hs["t0"])
                p = 1 if cover else prog(t, t_in, 0.3)
                if p <= 0: continue
                lay = hook_line(self.th, line, ep["hook"].get("highlight"))
                paste(im, lay, 0, 330 + i * 140, clamp(p * 2) * (1 - out_p), 0.7 + 0.3 * back_out(p),
                      rot=0 if cover else 1.0 * math.sin(t * 2.0 + i))
        # chart sheet
        if not cover and t >= self.cut - 0.1:
            sheet, pad = self._sheet(t)
            cp = ease_out(prog(t, self.cut - 0.05, 0.45))
            paste(im, sheet, self.cx - pad, self.card_y - pad - 140 * (1 - cp), clamp(cp * 1.6), rot=-0.8)
            bottom = self.card_y + self.ch
            o = self.seg["outro"]
            for i, b in enumerate(ep.get("beats", [])):
                s = self.seg[f"beat{i}"]; p = prog(t, s["t0"] - 0.1, 0.35); q = prog(t, o["t0"] - 0.1, 0.3)
                if p > 0 and q < 1:
                    paste(im, self._tip(b["text"]), (W - 960) / 2 - 20, bottom - 34, clamp(p * 2) * (1 - q), 0.8 + 0.2 * back_out(p), rot=1.2)
            p = prog(t, o["t0"] - 0.1, 0.4)
            if p > 0:
                paste(im, self._outro(t - o["t0"]), 0, bottom - 40, clamp(p * 2), 0.85 + 0.15 * back_out(p))
                if ep["outro"].get("comment"):
                    ask = self._ask(ep["outro"]["comment"]); q2 = prog(t, o["t0"] + 0.5, 0.35)
                    paste(im, ask, (W - ask.width) / 2, bottom + 80, clamp(q2 * 2), 0.8 + 0.2 * back_out(q2))
        if not cover: self.caps.draw(im, t)
        return im.convert("RGB")

    def cover(self): return self.frame(0.5, cover=True)
