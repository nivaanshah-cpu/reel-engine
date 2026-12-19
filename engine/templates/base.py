"""Shared drawing kit: fonts, stroked 'creator' text, cards, CapCut-style captions, easing."""
import functools, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from .. import VENDOR, ROOT

W, H, FPS = 1080, 1920, 30
# Instagram overlays: top ~220px (header), bottom ~380px (caption, buttons), right ~140px (action rail).
SAFE = {"top": 230, "bottom": H - 400, "left": 70, "right": W - 150}


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d) if d > 0 else float(t >= t0)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_in_out(x): return 3 * x * x - 2 * x * x * x
def back_out(x, s=1.7): x -= 1; return 1 + x * x * ((s + 1) * x + s)
def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font_dirs():
    return [VENDOR / "fonts", ROOT / "assets/fonts"]


@functools.lru_cache(None)
def font(name, size, wght=None):
    for d in font_dirs():
        p = Path(d) / name
        if p.exists():
            f = ImageFont.truetype(str(p), size, layout_engine=ImageFont.Layout.RAQM)
            try:  # variable fonts (e.g. Baloo 2): default to their heaviest weight unless told otherwise
                axes = f.get_variation_axes()
                f.set_variation_by_axes([wght or ax["maximum"] if i == 0 else ax["default"] for i, ax in enumerate(axes)])
            except Exception:
                pass
            return f
    raise FileNotFoundError(f"font {name} not found; run scripts/setup_vendor.sh")


def tw(f, s): return f.getlength(s)


def wrap(text, f, maxw):
    lines, cur = [], []
    for w in text.split():
        if cur and tw(f, " ".join(cur + [w])) > maxw:
            lines.append(" ".join(cur)); cur = [w]
        else:
            cur.append(w)
    if cur: lines.append(" ".join(cur))
    return lines


def stroked(d, xy, s, f, fill, stroke=0, stroke_fill=(0, 0, 0), anchor="la"):
    d.text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor)


def shadow_card(w, h, r, fill, blur=22, off=14, shadow_a=110, outline=None):
    pad = blur * 2
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + off, pad + w, pad + h + off), r, fill=(0, 0, 0, shadow_a))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill, outline=outline, width=3 if outline else 0)
    return im, pad


def paste(base, img, x, y, a=1.0, scale=1.0, rot=0.0):
    if a <= 0.003: return
    if abs(scale - 1) > 0.002 or rot:
        w, h = img.size
        if abs(scale - 1) > 0.002:
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            img = img.resize((nw, nh), Image.BICUBIC); x += (w - nw) / 2; y += (h - nh) / 2
        if rot:
            w2, h2 = img.size; img = img.rotate(rot, Image.BICUBIC, expand=True)
            x -= (img.width - w2) / 2; y -= (img.height - h2) / 2
    if a < 0.999:
        r, g, b, al = img.split(); img = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))
    base.alpha_composite(img, (int(x), int(y)))


class Captions:
    """CapCut-style burned captions: 1-3 word chunks, white with black stroke, active word in colour.
    Uses the voice timeline (word timings) so captions match the voice exactly."""

    def __init__(self, timeline, fnt, active=(255, 225, 77), max_chars=18, y=None, skip_keys=()):
        self.f, self.active, self.y = fnt, active, y or (SAFE["bottom"] - 150)
        self.chunks = []
        for line in timeline["lines"]:
            if line["key"] in skip_keys: continue
            cur = []
            for w in line["words"]:
                if cur and (len(" ".join(x["w"] for x in cur + [w])) > max_chars or cur[-1]["w"][-1:] in ",.?!।"):
                    self.chunks.append(cur); cur = []
                cur.append(w)
            if cur: self.chunks.append(cur)

    def draw(self, im, t):
        for c in self.chunks:
            if c[0]["t0"] - 0.04 <= t < c[-1]["t1"] + 0.06:
                lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
                words = [w["w"] for w in c]; sp = tw(self.f, " ")
                total = sum(tw(self.f, w) for w in words) + sp * (len(words) - 1)
                x = (W - total) / 2
                for w in c:
                    on = w["t0"] - 0.04 <= t < w["t1"] + 0.04
                    col = self.active if on else (255, 255, 255)
                    stroked(d, (x, 40), w["w"], self.f, col, 9, (0, 0, 0))
                    x += tw(self.f, w["w"]) + sp
                pop = ease_out(prog(t, c[0]["t0"] - 0.04, 0.12))
                paste(im, lay, 0, self.y, 1.0, 0.88 + 0.12 * pop)
                return
