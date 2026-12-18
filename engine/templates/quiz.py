"""quiz: "Ask your 9-year-old at dinner" questions with a 3-second countdown, then the answer.
Parent filter in the hook keeps it a parent reel (Hindi riddle pages pull young men otherwise)."""
import math
from PIL import Image, ImageDraw
from .base import W, prog, ease_out, back_out, clamp, wrap, paste, stroked
from .cards import CardsRenderer, common_validate

numbers_need_facts = False
COUNTDOWN = 3.0
validate = lambda ep: common_validate(ep, "items", 1, 4) + [
    f"item {i}: answer must index options" for i, it in enumerate(ep.get("items", [])) if not 0 <= it.get("answer", -1) < len(it.get("options", []))]


def voice_script(ep, pause):
    s = [{"key": "hook", "text": ep["hook"]["voice"], "pause": pause["after_hook"]}]
    for i, it in enumerate(ep["items"]):
        s.append({"key": f"i{i}_q", "text": it["voice_q"], "pause": COUNTDOWN})
        s.append({"key": f"i{i}_a", "text": it["voice_a"], "pause": pause["between"] + 0.4})
    return s + [{"key": "outro", "text": ep["outro"]["voice"], "pause": pause["end"]}]


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})] + ["." * 40 * len(ep.get("items", []))]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")
def fact_refs(ep): return [it["fact"] for it in ep.get("items", []) if it.get("fact")]
def number_lines(ep): return iter(())
def line_fact(ep, where): return None


class Renderer(CardsRenderer):
    def draw_item(self, i, t):
        it = self.ep["items"][i]; th = self.th; P = th.P
        fq, fo = th.f("display", 66), th.f("bold", 50)
        ql = wrap(it["q"], fq, 800)
        h = 70 + len(ql) * 84 + 40 + len(it["options"]) * 120 + 40
        card, pad = self.card(900, int(h)); d = ImageDraw.Draw(card); x = pad + 50; y = pad + 50
        for ln in ql: d.text((x, y), ln, font=fq, fill=P["ink"]); y += 84
        y += 30; q, a = self.seg[f"i{i}_q"], self.seg[f"i{i}_a"]
        reveal = prog(t, a["t0"] - 0.1, 0.3)
        for k, opt in enumerate(it["options"]):
            ok = k == it["answer"]
            fill = (60, 170, 90) if ok and reveal > 0 else (P["rule"] if reveal == 0 else (236, 233, 226))
            col = (255, 255, 255) if ok and reveal > 0 else (P["ink"] if reveal == 0 else P["muted"])
            d.rounded_rectangle((x, y, x + 800, y + 100), 50, fill=fill)
            d.text((x + 40, y + 50), f"{'ABCD'[k]}.  {opt}", font=fo, fill=col, anchor="lm"); y += 120
        lay = Image.new("RGBA", (W, card.height + 260)); paste(lay, card, (W - card.width) / 2 - 20, 0)
        # countdown ring between question end and answer
        c0 = q["t1"]; rem = c0 + COUNTDOWN - t
        if c0 <= t < c0 + COUNTDOWN:
            ring = Image.new("RGBA", (200, 200)); rd = ImageDraw.Draw(ring)
            rd.ellipse((10, 10, 190, 190), fill=(15, 15, 15, 230))
            rd.arc((10, 10, 190, 190), -90, -90 + 360 * (rem / COUNTDOWN), fill=P["highlight"], width=14)
            rd.text((100, 100), str(int(math.ceil(rem))), font=th.f("display", 90), fill=(255, 255, 255), anchor="mm")
            paste(lay, ring, (W - 200) / 2, card.height + 20)
        return lay
