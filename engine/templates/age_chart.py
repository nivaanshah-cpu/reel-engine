"""age_chart: "<topic> by age" chart reel (Hindi-first). Hook -> chart builds row by row with the voice
-> one practical tip -> save/comment ask. Looks like a creator-made reel: real footage behind, chunky
stroked captions, a clean table card, no decorative 'AI' styling.

Episode fields used:
  hook   {chip, lines[], highlight, voice}
  chart  {title, columns[3], rows[{cells[3], voice, fact}], footnote}
  beats  [{kind: tip, text, voice, fact?}]
  outro  {save, comment, voice}
  source_line, handle (optional override)
"""
import math
from PIL import Image, ImageDraw, ImageFilter
from .base import (W, H, SAFE, clamp, prog, ease_out, ease_in_out, back_out, hexrgb, font, tw, wrap,
                   stroked, shadow_card, paste, Captions)

numbers_need_facts = True


# ---------------- script-side API ----------------
def validate(ep):
    e = []
    for k in ("hook", "chart", "outro", "caption", "facts"):
        if k not in ep: e.append(f"missing {k}")
    if e: return e
    h, c = ep["hook"], ep["chart"]
    if not h.get("lines") or not h.get("voice"): e.append("hook needs lines[] and voice")
    if any(len(l) > 26 for l in h.get("lines", [])): e.append("hook line over 26 chars: too long to read in 2s")
    if len(c.get("columns", [])) != 3: e.append("chart.columns must have 3 entries")
    rows = c.get("rows", [])
    if not 2 <= len(rows) <= 5: e.append("chart needs 2-5 rows")
    for i, r in enumerate(rows):
        if len(r.get("cells", [])) != 3: e.append(f"row {i}: needs 3 cells")
        if not r.get("voice"): e.append(f"row {i}: needs voice")
    if len(ep.get("beats", [])) > 2: e.append("max 2 beats after the chart")
    return e


def voice_script(ep, pause):
    s = [{"key": "hook", "text": ep["hook"]["voice"], "pause": pause["after_hook"]}]
    for i, r in enumerate(ep["chart"]["rows"]):
        s.append({"key": f"row{i}", "text": r["voice"], "pause": pause["between"]})
    for i, b in enumerate(ep.get("beats", [])):
        s.append({"key": f"beat{i}", "text": b["voice"], "pause": pause["between"] + 0.15})
    s.append({"key": "outro", "text": ep["outro"]["voice"], "pause": pause["end"]})
    return s


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")


def fact_refs(ep):
    refs = [r["fact"] for r in ep.get("chart", {}).get("rows", []) if r.get("fact")]
    refs += [b["fact"] for b in ep.get("beats", []) if b.get("fact")]
    return refs


def number_lines(ep):
    for i, r in enumerate(ep.get("chart", {}).get("rows", [])):
        yield f"chart.rows[{i}]", " ".join(r.get("cells", [])) + " " + r.get("voice", "")
    for i, b in enumerate(ep.get("beats", [])):
        yield f"beats[{i}]", b.get("text", "") + " " + b.get("voice", "")


def line_fact(ep, where):
    i = int(where.split("[")[1].rstrip("]"))
    obj = ep["chart"]["rows"][i] if where.startswith("chart") else ep["beats"][i]
    return obj.get("fact")


# ---------------- renderer ----------------
class Renderer:
    def __init__(self, ep, niche, tl, background):
        self.ep, self.n, self.tl, self.bg = ep, niche, tl, background
        b = niche["brand"]
        self.P = {k: hexrgb(v) for k, v in b["palette"].items()}
        F = b["fonts"]
        self.f_hook = font(F["display"], 96)
        self.f_title = font(F["display"], 70)
        self.f_chip = font(F["bold"], 36)
        self.f_head = font(F["bold"], 38)
        self.f_cell = font(F["bold"], 56)
        self.f_cell_b = font(F["display"], 58)
        self.f_small = font(F["body"], 28)
        self.f_tip = font(F["bold"], 42)
        self.f_cap = font(F["display"], 74)
        self.f_out = font(F["display"], 64)
        self.seg = {l["key"]: l for l in tl["lines"]}
        self.dur = tl["duration"]
        self.hook_end = self.seg["hook"]["t1"] + 0.25
        skip = ["hook", "outro"] + [k for k in self.seg if k.startswith("beat")]
        self.caps = Captions(tl, self.f_cap, self.P["highlight"], niche["captions"]["max_chars"], y=SAFE["bottom"] - 165, skip_keys=skip)
        self._build_card()

    # --- static pieces ---
    def _build_card(self):
        c, P = self.ep["chart"], self.P
        self.cw = 930; self.cx = (W - self.cw) // 2 - 25
        self.hh, self.rh = 118, 168
        self.n_rows = len(c["rows"])
        foot = 64 if c.get("footnote") else 0
        self.ch = self.hh + self.rh * self.n_rows + foot + 58
        self.card_y = 500
        ratios = [0.34, 0.33, 0.33]
        self.colx = [0]
        for r in ratios[:-1]: self.colx.append(self.colx[-1] + int(self.cw * r))
        self.colw = [int(self.cw * r) for r in ratios]

    def _card(self, t):
        c, P = self.ep["chart"], self.P
        if not hasattr(self, "_base"):
            self._base = shadow_card(self.cw, self.ch, 34, P["card"] + (255,), blur=24, off=16, shadow_a=140)
        card, pad = self._base[0].copy(), self._base[1]
        d = ImageDraw.Draw(card)
        x0, y0 = pad, pad
        d.rounded_rectangle((x0, y0, x0 + self.cw, y0 + self.hh + 34), 34, fill=P["header"])
        d.rectangle((x0, y0 + self.hh - 2, x0 + self.cw, y0 + self.hh + 34), fill=P["card"])
        d.rectangle((x0, y0 + 34, x0 + self.cw, y0 + self.hh), fill=P["header"])
        for j, col in enumerate(c["columns"]):
            cx = x0 + self.colx[j] + self.colw[j] / 2
            d.text((cx, y0 + self.hh / 2 + 2), col, font=self.f_head, fill=(255, 255, 255), anchor="mm")
        rows = c["rows"]
        active = None
        for i in range(len(rows)):
            s = self.seg.get(f"row{i}")
            if s and s["t0"] - 0.1 <= t < s["t1"] + 0.2: active = i
        for i, r in enumerate(rows):
            s = self.seg[f"row{i}"]
            p = ease_out(prog(t, s["t0"] - 0.12, 0.35))
            ry = y0 + self.hh + i * self.rh
            if i > 0:
                d.line((x0 + 30, ry, x0 + self.cw - 30, ry), fill=P["rule"], width=2)
            if p <= 0: continue
            if i == active:
                d.rounded_rectangle((x0 + 12, ry + 8, x0 + self.cw - 12, ry + self.rh - 8), 22, fill=P["row_active"])
            lay = Image.new("RGBA", (self.cw, self.rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            for j, cell in enumerate(r["cells"]):
                f = self.f_cell_b if j == 2 else self.f_cell
                col = P["accent"] if j == 2 else P["ink"]
                lines = wrap(cell, f, self.colw[j] - 24)
                if len(lines) > 1:
                    f = font(self.n["brand"]["fonts"]["bold"], 38); lines = wrap(cell, f, self.colw[j] - 20)
                lh = f.size * 1.18; yy = self.rh / 2 - lh * (len(lines) - 1) / 2
                for k, ln in enumerate(lines):
                    ld.text((self.colx[j] + self.colw[j] / 2, yy + k * lh), ln, font=f, fill=col, anchor="mm")
            paste(card, lay, x0 + 60 * (1 - p), ry, clamp(p * 1.6))
        fy = y0 + self.hh + self.n_rows * self.rh
        if c.get("footnote"):
            d.text((x0 + 36, fy + 18), c["footnote"], font=self.f_small, fill=P["muted"])
            fy += 64
        d.line((x0 + 30, fy + 4, x0 + self.cw - 30, fy + 4), fill=P["rule"], width=2)
        d.text((x0 + 36, fy + 16), self.ep.get("source_line", ""), font=self.f_small, fill=P["muted"])
        handle = self.ep.get("handle") or self.n.get("handle", "")
        d.text((x0 + self.cw - 36, fy + 16), handle, font=self.f_small, fill=P["muted"], anchor="ra")
        return card, pad

    def _chip(self, txt):
        w = int(tw(self.f_chip, txt)) + 64
        im = Image.new("RGBA", (w, 74), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, 72), 36, fill=self.P["accent"])
        d.text((w / 2, 37), txt, font=self.f_chip, fill=(255, 255, 255), anchor="mm")
        return im

    def _hook_line(self, line, hl):
        f = self.f_hook
        lay = Image.new("RGBA", (W, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        x = (W - tw(f, line) - (18 if hl and hl in line else 0)) / 2; y = 20
        if hl and hl in line:
            a, b = line.split(hl, 1)
            for part, is_hl in ((a, False), (hl, True), (b, False)):
                if not part: continue
                pw = tw(f, part)
                if is_hl:
                    d.rounded_rectangle((x - 14, y + 6, x + pw + 14, y + 128), 20, fill=self.P["highlight"])
                    d.text((x, y), part, font=f, fill=(15, 15, 15))
                else:
                    stroked(d, (x, y), part, f, (255, 255, 255), 10)
                x += pw + (18 if is_hl else 0)
        else:
            stroked(d, (x, y), line, f, (255, 255, 255), 10)
        return lay

    # --- frame ---
    def frame(self, t, cover=False):
        im = self.bg(t)
        P, ep = self.P, self.ep
        h = ep["hook"]
        out_p = 0.0 if cover else ease_in_out(prog(t, self.hook_end - 0.35, 0.45))
        # chip (always) - moves up with title
        chip = self._chip(h.get("chip", ""))
        paste(im, chip, (W - chip.width) / 2, 330 - 50 * out_p, ease_out(prog(t, 0, 0.3)) if not cover else 1)
        # hook lines (big, centre) -> fade/scale out
        if out_p < 1:
            hw = self.seg["hook"]["words"]
            n = len(h["lines"])
            for i, line in enumerate(h["lines"]):
                t_in = 0 if cover else (hw[min(len(hw) - 1, int(i * len(hw) / n))]["t0"] - 0.15 if hw else i * 0.6)
                p = 1 if cover else prog(t, max(0, t_in), 0.32)
                if p <= 0: continue
                lay = self._hook_line(line, h.get("highlight"))
                y = 640 + i * 150 - 40 * out_p
                paste(im, lay, 0, y, clamp(p * 2) * (1 - out_p), (0.7 + 0.3 * back_out(p)) * (1 - 0.2 * out_p),
                      rot=0 if cover else 1.2 * math.sin(t * 2.0 + i))
        # title above the card
        if out_p > 0:
            title = ep["chart"].get("title", "")
            lay = Image.new("RGBA", (W, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            stroked(d, (W / 2, 55), title, self.f_title, (255, 255, 255), 8, anchor="mm")
            paste(im, lay, 0, 360 + 20 * (1 - out_p), out_p)
            card, pad = self._card(t)
            cp = ease_out(prog(t, self.hook_end - 0.2, 0.5))
            paste(im, card, self.cx - pad, self.card_y - pad + 120 * (1 - cp), clamp(cp * 1.5))
        # beats: sticky tip banner under the card
        card_bottom = self.card_y + self.ch
        for i, b in enumerate(ep.get("beats", [])):
            s = self.seg[f"beat{i}"]; o = self.seg["outro"]
            p = prog(t, s["t0"] - 0.1, 0.35); q = prog(t, o["t0"] - 0.1, 0.3)
            if p > 0 and q < 1:
                paste(im, self._tip(b["text"]), (W - 940) / 2 - 20, card_bottom - 40, clamp(p * 2) * (1 - q), 0.8 + 0.2 * back_out(p), rot=-1.5)
        # outro: save + comment ask
        o = self.seg["outro"]; p = prog(t, o["t0"] - 0.1, 0.4)
        if p > 0:
            paste(im, self._outro(t - o["t0"]), 0, card_bottom - 30, clamp(p * 2), 0.85 + 0.15 * back_out(p))
        if not cover:
            self.caps.draw(im, t)
        return im.convert("RGB")

    def _tip(self, text):
        f = self.f_tip; lines = wrap(text, f, 790)
        hgt = 60 + len(lines) * 62
        im = Image.new("RGBA", (980, hgt + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 24, 960, hgt + 18), 18, fill=(0, 0, 0, 120))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
        d.rounded_rectangle((20, 10, 960, hgt), 18, fill=self.P["highlight"])
        d.ellipse((50, 34, 112, 96), fill=(15, 15, 15)); d.text((81, 66), "!", font=self.f_tip, fill=self.P["highlight"], anchor="mm")
        for k, ln in enumerate(lines):
            d.text((140, 36 + k * 62), ln, font=f, fill=(15, 15, 15))
        return im

    def _outro(self, dt):
        o = self.ep["outro"]; im = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        f = self.f_out; s = o.get("save", "सेव करें")
        bw = int(tw(f, s)) + 170; bx = (W - bw) / 2
        pulse = 1 + 0.04 * math.sin(max(0, dt) * 7) * (dt > 0.4)
        btn = Image.new("RGBA", (bw, 120), (0, 0, 0, 0)); bd = ImageDraw.Draw(btn)
        bd.rounded_rectangle((0, 0, bw - 1, 118), 59, fill=(15, 15, 15))
        bx0 = 50; bd.polygon([(bx0, 30), (bx0 + 44, 30), (bx0 + 44, 92), (bx0 + 22, 74), (bx0, 92)], fill=self.P["highlight"])
        bd.text((bx0 + 70, 58), s, font=f, fill=(255, 255, 255), anchor="lm")
        paste(im, btn, bx, 20, 1, pulse)
        c = o.get("comment", "")
        if c:
            stroked(d, (W / 2, 205), c, self.f_tip, (255, 255, 255), 7, anchor="mm")
        return im

    def cover(self):
        # grid cover: the hook, fully shown, over the opening shot
        return self.frame(0.6, cover=True)
