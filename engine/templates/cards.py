"""Base for text-over-footage formats (list_cards, swap_cards, quiz, myth_fact): hook -> one card per
item synced to the voice -> save ask. Subclasses define items(), the script and draw_item()."""
import math
from PIL import Image, ImageDraw
from .base import W, H, SAFE, clamp, prog, ease_out, ease_in_out, back_out, wrap, stroked, paste, shadow_card, tw
from .common import Theme, draw_hook, save_button, chip, dots, handle_mark, basic_hook_checks


class CardsRenderer:
    def __init__(self, ep, niche, tl, background):
        self.ep, self.n, self.tl, self.bg = ep, niche, tl, background
        self.th = Theme(niche); self.seg = {l["key"]: l for l in tl["lines"]}
        self.hook_end = self.seg["hook"]["t1"] + 0.25
        self.windows = self.item_windows()

    def item_windows(self):
        """{i: (t0, t1)} for each item, from its first to its last voice line."""
        out = {}
        for l in self.tl["lines"]:
            if l["key"].startswith("i"):
                i = int(l["key"][1:].split("_")[0]); a, b = out.get(i, (l["t0"], l["t1"]))
                out[i] = (min(a, l["t0"]), max(b, l["t1"]))
        keys = sorted(out)
        for k, nk in zip(keys, keys[1:]): out[k] = (out[k][0], out[nk][0] - 0.05)
        if keys: out[keys[-1]] = (out[keys[-1]][0], self.seg["outro"]["t0"] - 0.05)
        return out

    def card(self, w, h, fill=None):
        if not hasattr(self, "_cards"): self._cards = {}
        k = (w, h, fill)
        if k not in self._cards: self._cards[k] = shadow_card(w, h, 40, (fill or self.th.P["card"]) + (255,), blur=22, off=14, shadow_a=130)
        c, pad = self._cards[k]; return c.copy(), pad

    def text_block(self, d, x, y, text, f, fill, maxw, lh=1.2, anchor_center=False):
        lines = wrap(text, f, maxw)
        for k, ln in enumerate(lines):
            if anchor_center: d.text((x, y + k * f.size * lh), ln, font=f, fill=fill, anchor="ma")
            else: d.text((x, y + k * f.size * lh), ln, font=f, fill=fill)
        return y + len(lines) * f.size * lh

    def frame(self, t, cover=False):
        im = self.bg(t); th, ep = self.th, self.ep; h = ep["hook"]
        out_p = 0.0 if cover else ease_in_out(prog(t, self.hook_end - 0.35, 0.45))
        if h.get("chip"):
            c = chip(th, h["chip"]); paste(im, c, (W - c.width) / 2, 300 - 40 * out_p, 1 if cover else ease_out(prog(t, 0, .3)))
        if out_p < 1: draw_hook(im, th, h, self.seg["hook"], t, cover, out_p=out_p)
        if out_p > 0 and ep.get("title"):
            lay = Image.new("RGBA", (W, 120)); d = ImageDraw.Draw(lay)
            stroked(d, (W / 2, 60), ep["title"], th.f("display", 64), (255, 255, 255), 8, anchor="mm")
            paste(im, lay, 0, 350, out_p)
        o = self.seg["outro"]
        if not cover:
            for i, (a, b) in self.windows.items():
                if a - 0.15 <= t < b:
                    pin, pout = prog(t, a - 0.15, 0.4), prog(t, b - 0.25, 0.25)
                    lay = self.draw_item(i, t)
                    paste(im, lay, 0, 500 + 80 * (1 - ease_out(pin)) - 60 * ease_out(pout), clamp(pin * 2) * (1 - pout), 0.94 + 0.06 * back_out(pin))
                    dots(im, len(self.windows), i, SAFE["bottom"] - 40, th, clamp(pin * 2))
            q = prog(t, o["t0"] - 0.1, 0.4)
            if q > 0:
                self.draw_outro(im, t, q)
        handle_mark(im, th, ep.get("handle") or self.n.get("handle"))
        return im.convert("RGB")

    def draw_outro(self, im, t, q):
        o = self.ep["outro"]; th = self.th
        if o.get("summary"):
            lay = Image.new("RGBA", (W, 600)); d = ImageDraw.Draw(lay)
            y = 0
            for line in o["summary"]:
                y = self.text_block(d, W / 2, y, line, th.f("bold", 50), (255, 255, 255), 900, anchor_center=True) + 14
            paste(im, lay, 0, 520, clamp(q * 2))
        paste(im, save_button(th, o.get("save", "सेव करें"), o.get("comment", ""), t - self.seg["outro"]["t0"]), 0, 1150, clamp(q * 2), 0.85 + 0.15 * back_out(q))

    def cover(self): return self.frame(0.6, cover=True)


def common_validate(ep, key, lo=2, hi=7):
    e = basic_hook_checks(ep)
    n = len(ep.get(key, []))
    if not lo <= n <= hi: e.append(f"{key}: needs {lo}-{hi} entries")
    for k in ("outro", "caption", "facts"):
        if k not in ep: e.append(f"missing {k}")
    return e
