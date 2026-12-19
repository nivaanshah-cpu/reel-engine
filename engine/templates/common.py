"""Pieces shared by templates: theme (fonts/palette from the niche), big hook text with a highlighted
phrase, chip, save button, progress dots, and generic script helpers."""
import math, re
from PIL import Image, ImageDraw, ImageFilter
from .base import W, H, SAFE, clamp, prog, ease_out, back_out, hexrgb, font, tw, wrap, stroked, paste


class Theme:
    def __init__(self, niche):
        b = niche["brand"]; self.P = {k: hexrgb(v) for k, v in b["palette"].items()}; F = b["fonts"]; self.F = F
        self.hook = font(F["display"], 96); self.title = font(F["display"], 70); self.chip = font(F["bold"], 36)
        self.big = font(F["display"], 84); self.mid = font(F["bold"], 56); self.body = font(F["bold"], 46)
        self.small = font(F["body"], 30); self.cap = font(F["display"], 74); self.num = font(F["display"], 180)

    def f(self, kind, size): return font(self.F[kind], size)


def hook_line(th, line, hl, f=None):
    f = f or th.hook
    lay = Image.new("RGBA", (W, int(f.size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    has = bool(hl and hl in line)
    x = (W - tw(f, line) - (18 if has else 0)) / 2; y = int(f.size * 0.2)
    if has:
        a, b = line.split(hl, 1)
        for part, is_hl in ((a, False), (hl, True), (b, False)):
            if not part: continue
            pw = tw(f, part)
            if is_hl:
                d.rounded_rectangle((x - 14, y + 6, x + pw + 14, y + f.size * 1.33), 20, fill=th.P["highlight"])
                d.text((x, y), part, font=f, fill=(15, 15, 15))
            else:
                stroked(d, (x, y), part, f, (255, 255, 255), max(6, f.size // 10))
            x += pw + (18 if is_hl else 0)
    else:
        stroked(d, (x, y), line, f, (255, 255, 255), max(6, f.size // 10))
    return lay


def draw_hook(im, th, hook, seg, t, cover=False, y0=640, out_p=0.0):
    """Big centred hook lines that pop in with the voice."""
    hw = seg["words"] if seg else []; n = len(hook["lines"])
    for i, line in enumerate(hook["lines"]):
        t_in = 0 if cover else (hw[min(len(hw) - 1, int(i * len(hw) / n))]["t0"] - 0.15 if hw else i * 0.6)
        p = 1 if cover else prog(t, max(0, t_in), 0.32)
        if p <= 0: continue
        lay = hook_line(th, line, hook.get("highlight"))
        paste(im, lay, 0, y0 + i * 150 - 40 * out_p, clamp(p * 2) * (1 - out_p), (0.7 + 0.3 * back_out(p)) * (1 - 0.2 * out_p),
              rot=0 if cover else 1.2 * math.sin(t * 2.0 + i))


def chip(th, txt, fill=None):
    w = int(tw(th.chip, txt)) + 64
    im = Image.new("RGBA", (w, 74), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 72), 36, fill=fill or th.P["accent"])
    d.text((w / 2, 37), txt, font=th.chip, fill=(255, 255, 255), anchor="mm")
    return im


def save_button(th, label, comment, dt):
    im = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = th.f("display", 64)
    bw = int(tw(f, label)) + 170; bx = (W - bw) / 2
    pulse = 1 + 0.04 * math.sin(max(0, dt) * 7) * (dt > 0.4)
    btn = Image.new("RGBA", (bw, 120), (0, 0, 0, 0)); bd = ImageDraw.Draw(btn)
    bd.rounded_rectangle((0, 0, bw - 1, 118), 59, fill=(15, 15, 15))
    bx0 = 50; bd.polygon([(bx0, 30), (bx0 + 44, 30), (bx0 + 44, 92), (bx0 + 22, 74), (bx0, 92)], fill=th.P["highlight"])
    bd.text((bx0 + 70, 58), label, font=f, fill=(255, 255, 255), anchor="lm")
    paste(im, btn, bx, 20, 1, pulse)
    if comment: stroked(d, (W / 2, 205), comment, th.f("bold", 42), (255, 255, 255), 7, anchor="mm")
    return im


def dots(im, n, active, y, th, a=1.0):
    d = ImageDraw.Draw(im, "RGBA"); gap = 34; x0 = W / 2 - gap * (n - 1) / 2
    for i in range(n):
        r = 10 if i == active else 7
        c = th.P["highlight"] + (int(255 * a),) if i <= active else (255, 255, 255, int(110 * a))
        d.ellipse((x0 + i * gap - r, y - r, x0 + i * gap + r, y + r), fill=c)


def handle_mark(im, th, handle):
    if not handle: return
    d = ImageDraw.Draw(im, "RGBA")
    stroked(d, (W / 2, SAFE["bottom"] + 20), handle, th.small, (255, 255, 255, 200), 3, (0, 0, 0, 160), anchor="mm")


def number_issue(text):
    return bool(re.search(r"\d", text))


def basic_hook_checks(ep):
    e = []; h = ep.get("hook", {})
    if not h.get("lines") or not h.get("voice"): e.append("hook needs lines[] and voice")
    if any(len(l) > 26 for l in h.get("lines", [])): e.append("hook line over 26 chars")
    return e
