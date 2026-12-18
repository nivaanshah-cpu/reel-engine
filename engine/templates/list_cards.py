"""list_cards: "5 things ..." numbered tips, one big card per item over footage (faceless text-list style)."""
from PIL import Image, ImageDraw
from .base import W, prog, ease_out, stroked, paste
from .cards import CardsRenderer, common_validate

numbers_need_facts = True
validate = lambda ep: common_validate(ep, "items")


def voice_script(ep, pause):
    s = [{"key": "hook", "text": ep["hook"]["voice"], "pause": pause["after_hook"]}]
    s += [{"key": f"i{i}", "text": it["voice"], "pause": pause["between"] + 0.2} for i, it in enumerate(ep["items"])]
    return s + [{"key": "outro", "text": ep["outro"]["voice"], "pause": pause["end"]}]


def voice_lines(ep): return [x["text"] for x in voice_script(ep, {"after_hook": 0, "between": 0, "end": 0})]
def hook_voice(ep): return ep.get("hook", {}).get("voice", "")
def fact_refs(ep): return [it["fact"] for it in ep.get("items", []) if it.get("fact")]
def number_lines(ep):
    for i, it in enumerate(ep.get("items", [])): yield f"items[{i}]", it.get("title", "") + " " + it.get("sub", "") + " " + it.get("voice", "")
def line_fact(ep, where): return ep["items"][int(where.split("[")[1][:-1])].get("fact")


class Renderer(CardsRenderer):
    def draw_item(self, i, t):
        it = self.ep["items"][i]; th = self.th
        lay = Image.new("RGBA", (W, 900)); d = ImageDraw.Draw(lay)
        stroked(d, (90, 0), f"{i + 1:02d}", th.num, th.P["highlight"], 10)
        y = self.text_block_stroked(d, 90, 230, it["title"], th.f("display", 80), 880)
        if it.get("sub"):
            p = ease_out(prog(t, self.windows[i][0] + 0.6, 0.4))
            sub = Image.new("RGBA", (W, 400)); sd = ImageDraw.Draw(sub)
            self.text_block_stroked(sd, 90, 0, it["sub"], th.f("bold", 48), 860, color=(255, 255, 255), stroke=6)
            paste(lay, sub, 0, y + 30, p)
        return lay

    def text_block_stroked(self, d, x, y, text, f, maxw, color=(255, 255, 255), stroke=9):
        from .base import wrap
        for k, ln in enumerate(wrap(text, f, maxw)):
            stroked(d, (x, y + k * f.size * 1.22), ln, f, color, stroke)
        return y + len(wrap(text, f, maxw)) * f.size * 1.22
