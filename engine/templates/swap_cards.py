"""swap_cards: "say this, not that" lines for one parenting moment (the After 6 format)."""
from PIL import Image, ImageDraw
from .base import W, prog, ease_out, ease_in_out, clamp, wrap, paste
from .cards import CardsRenderer, common_validate

numbers_need_facts = False
validate = lambda ep: common_validate(ep, "items", 2, 6)


def voice_script(ep, pause):
    s = [{"key": "hook", "text": ep["hook"]["voice"], "pause": pause["after_hook"]}]
    for i, it in enumerate(ep["items"]):
        s.append({"key": f"i{i}_not", "text": it["voice_not"], "speaker": it.get("speaker_not"), "pause": 0.3})
        s.append({"key": f"i{i}_say", "text": it["voice_say"], "speaker": it.get("speaker_say"), "pause": pause["between"] + 0.4})
    return s + [{"key": "outro", "text": ep["outro"]["voice"], "pause": pause["end"]}]


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")
def fact_refs(ep): return []
def number_lines(ep): return iter(())
def line_fact(ep, where): return None


class Renderer(CardsRenderer):
    def draw_item(self, i, t):
        it = self.ep["items"][i]; th = self.th; P = th.P
        fn, fs, fl = th.f("bold", 50), th.f("display", 70), th.f("bold", 34)
        nl, sl = wrap(it["not"], fn, 780), wrap(it["say"], fs, 780)
        h = 120 + len(nl) * 64 + 90 + len(sl) * 88 + 60
        card, pad = self.card(900, int(h)); d = ImageDraw.Draw(card); x = pad + 60; y = pad + 50
        a = self.seg[f"i{i}_not"]; b = self.seg[f"i{i}_say"]
        d.text((x, y), it.get("label_not", "ये नहीं"), font=fl, fill=P["muted"]); y += 56
        sp = ease_in_out(prog(t, a["t1"] - 0.25, 0.4))
        for k, ln in enumerate(nl):
            d.text((x, y), ln, font=fn, fill=P["muted"]); lw = fn.getlength(ln); lp = clamp(sp * len(nl) - k)
            if lp > 0: d.line((x - 6, y + 34, x - 6 + (lw + 12) * lp, y + 30), fill=(224, 70, 60), width=7)
            y += 64
        y += 30; p = ease_out(prog(t, b["t0"] - 0.2, 0.35))
        d.text((x, y), it.get("label_say", "ये बोलें"), font=fl, fill=P["accent"] if p > 0 else P["rule"]); y += 56
        for ln in sl:
            d.text((x, y + 10 * (1 - p)), ln, font=fs, fill=P["ink"] + (int(255 * p),)); y += 88
        lay = Image.new("RGBA", (W, card.height)); paste(lay, card, (W - card.width) / 2 - 20, 0)
        return lay
