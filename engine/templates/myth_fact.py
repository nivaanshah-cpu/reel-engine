"""myth_fact: common belief -> stamped MYTH -> the sourced fact (each fact needs a source)."""
from PIL import Image, ImageDraw
from .base import W, prog, ease_out, back_out, clamp, wrap, paste
from .cards import CardsRenderer, common_validate

numbers_need_facts = True
validate = lambda ep: common_validate(ep, "items", 1, 4) + [f"item {i}: needs fact id" for i, it in enumerate(ep.get("items", [])) if not it.get("fact")]


def voice_script(ep, pause):
    s = [{"key": "hook", "text": ep["hook"]["voice"], "pause": pause["after_hook"]}]
    for i, it in enumerate(ep["items"]):
        s.append({"key": f"i{i}_myth", "text": it["voice_myth"], "pause": 0.45})
        s.append({"key": f"i{i}_fact", "text": it["voice_fact"], "pause": pause["between"] + 0.4})
    return s + [{"key": "outro", "text": ep["outro"]["voice"], "pause": pause["end"]}]


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")
def fact_refs(ep): return [it["fact"] for it in ep.get("items", []) if it.get("fact")]
def number_lines(ep):
    for i, it in enumerate(ep.get("items", [])): yield f"items[{i}]", it.get("myth", "") + " " + it.get("fact_text", "") + " " + it.get("voice_fact", "")
def line_fact(ep, where): return ep["items"][int(where.split("[")[1][:-1])].get("fact")


def stamp(text, color, f):
    w = int(f.getlength(text)) + 60; im = Image.new("RGBA", (w, 110)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, 104), 16, outline=color, width=8); d.text((w / 2, 56), text, font=f, fill=color, anchor="mm")
    return im


class Renderer(CardsRenderer):
    def draw_item(self, i, t):
        it = self.ep["items"][i]; th = self.th; P = th.P; f1, f2 = th.f("bold", 54), th.f("display", 62)
        ml, fl = wrap(it["myth"], f1, 780), wrap(it["fact_text"], f2, 780)
        h = 90 + len(ml) * 70 + 150 + len(fl) * 80 + 60
        card, pad = self.card(900, int(h)); d = ImageDraw.Draw(card); x = pad + 60; y = pad + 50
        a, b = self.seg[f"i{i}_myth"], self.seg[f"i{i}_fact"]
        for ln in ml: d.text((x, y), ln, font=f1, fill=P["muted"]); y += 70
        sm = prog(t, a["t1"] - 0.1, 0.25)
        if sm > 0: paste(card, stamp(it.get("myth_label", "MYTH"), (214, 48, 49), th.f("display", 58)), x + 420, pad + 20, clamp(sm * 2), 1.5 - 0.5 * ease_out(sm), rot=-8)
        y += 40; p = ease_out(prog(t, b["t0"] - 0.2, 0.35))
        if p > 0:
            paste(card, stamp(it.get("fact_label", "FACT"), (39, 140, 72), th.f("display", 46)), x, y, clamp(p * 2), 0.8 + 0.2 * back_out(p))
            y += 130
            for ln in fl: d.text((x, y + 10 * (1 - p)), ln, font=f2, fill=P["ink"] + (int(255 * p),)); y += 80
        lay = Image.new("RGBA", (W, card.height)); paste(lay, card, (W - card.width) / 2 - 20, 0)
        return lay
