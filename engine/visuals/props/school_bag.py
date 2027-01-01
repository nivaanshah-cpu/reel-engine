"""Props for carrying a school bag.
{"type": "bucket_reach", "x": 560, "y": 1400, "near": 3.0}    a figure holds a water bucket at arm's length, then close at "near"
{"type": "packed_bag", "x": 690, "y": 1390, "load": 0.8}      side view of a bag: heavy books slide in on the side next to the back
{"type": "spine_bag", "x": 690, "y": 1400, "on": 0.6}         back view: the spine stays straight when the bag's two straps go on"""
import math
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth
from ..toon2d_props import font, text_w, draw_text

NAVY, CORAL, MINT, SKY, YEL, SIL = "#000078", "#FF6B5B", "#3DDC97", "#4FC3F7", "#FFC93C", "#D5DAE3"


def _tag(cv, s, x, y, c, ink=NAVY, size=38):
    f = font(size, "Poppins-Black.ttf"); w = text_w(s, f) + 44
    rrect(cv, x - w / 2, y - size * .8, x + w / 2, y + size * .8, size * .8, fill(col(c))); draw_text(cv, s, x, y + size * .36, f, col(ink))


def _bucket(cv, p, t, sc, W, H):
    k = smooth(clamp((t - p.get("near", 3)) / .7)); cv.save(); cv.translate(p.get("x", 560), p.get("y", 1400)); cv.scale(sc, sc)
    oval(cv, 40, 8, 250, 20, fill(col("#000000", 90), blur=10)); lean = 9 * (1 - k); c = col(SIL)
    for dx in (-28, 28): lin(cv, dx, -190, dx * 1.3, -14, stroke(col("#8E9BB8"), 44))
    cv.save(); cv.translate(0, -190); cv.rotate(-lean)   # leans back against the far bucket
    rrect(cv, -62, -230, 62, 20, 52, fill(c)); oval(cv, 0, -296, 58, 60, fill(c)); cv.restore()
    a = math.radians(-lean); hx, hy = 300 - 205 * k, -350 + 130 * k + (6 * math.sin(t * 22) * (1 - k))
    sx, sy = 30 + 180 * math.sin(a), -370
    arm = skia.Path(); arm.moveTo(sx, sy); arm.quadTo((sx + hx) / 2 + 30 * k, (sy + hy) / 2 + 60 * k, hx, hy); cv.drawPath(arm, stroke(col("#AEB6C4"), 36))
    h = skia.Path(); h.moveTo(hx - 58, hy + 96); h.quadTo(hx, hy - 86, hx + 58, hy + 96); cv.drawPath(h, stroke(col("#FFFFFF"), 7))
    b = skia.Path(); b.moveTo(hx - 66, hy + 92); b.lineTo(hx + 66, hy + 92); b.lineTo(hx + 50, hy + 212); b.lineTo(hx - 50, hy + 212); b.close()
    cv.drawPath(b, fill(col(CORAL if k < .5 else MINT))); oval(cv, hx, hy + 92, 66, 15, fill(col(SKY)))
    _tag(cv, "BHAARI" if k < .5 else "AASAAN", 190 if k < .5 else 190, -470, CORAL if k < .5 else MINT, "#FFFFFF" if k < .5 else NAVY)
    cv.restore()


def _packed(cv, p, t, sc, W, H):
    l = p.get("load", .8); cv.save(); cv.translate(p.get("x", 690), p.get("y", 1390)); cv.scale(sc, sc)
    oval(cv, 20, 8, 230, 20, fill(col("#000000", 90), blur=10))
    rrect(cv, -290, -560, -135, 0, 40, fill(col(SIL)))   # the back it rests on
    f = font(36, "Poppins-Black.ttf"); cv.save(); cv.translate(-228, -280); cv.rotate(-90); draw_text(cv, "PEETH", 0, 0, f, col(NAVY)); cv.restore()
    s = skia.Path(); s.moveTo(-112, -400); s.cubicTo(-200, -440, -200, -120, -112, -90); cv.drawPath(s, stroke(col("#1E88C7"), 22))
    b = skia.Path(); b.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-122, -470, 190, 0), 70, 70)); cv.drawPath(b, fill(col("#123A78"))); cv.drawPath(b, stroke(col(SKY), 14))
    for i, (w, h, c) in enumerate([(54, 350, CORAL), (48, 320, YEL), (26, 220, MINT), (22, 180, "#B38CFF")]):   # heavy ones first, next to the back
        k = smooth(clamp((t - l - i * .28) / .4)); x = [-98, -40, 40, 78][i]; q = skia.Paint(); q.setAlphaf(k); cv.saveLayer(None, q)
        y = -24 - 260 * (1 - k); rrect(cv, x, y - h, x + w, y, 8, fill(col(c))); lin(cv, x + 9, y - h + 34, x + w - 9, y - h + 34, stroke(col("#FFFFFF", 170), 5)); cv.restore()
    a = clamp((t - l - .9) / .3)
    if a > 0: _tag(cv, "BHAARI YAHAN", -20, -530, YEL, NAVY, 34)
    cv.restore()


def _spine(cv, p, t, sc, W, H):
    k = smooth(clamp((t - p.get("on", .6)) / .6)); cv.save(); cv.translate(p.get("x", 690), p.get("y", 1400)); cv.scale(sc, sc)
    oval(cv, 0, 8, 210, 20, fill(col("#000000", 90), blur=10)); c = col("#3A4F9C")
    oval(cv, 0, -520, 70, 74, fill(c)); rrect(cv, -22, -460, 22, -400, 10, fill(c))
    rrect(cv, -140, -420, 140, 0, 76, fill(c))
    q = skia.Paint(); q.setAlphaf(k); cv.saveLayer(None, q); dy = -70 * (1 - k)   # bag shown as an outline, spine stays visible
    rrect(cv, -104, -330 + dy, 104, -50 + dy, 46, fill(col(CORAL, 90))); rrect(cv, -104, -330 + dy, 104, -50 + dy, 46, stroke(col(CORAL), 12))
    for d in (-1, 1): lin(cv, d * 74, -322 + dy, d * 92, -412 + dy, stroke(col(CORAL), 24))
    cv.restore()
    for i in range(11):
        y = -440 + i * 38; rrect(cv, -25, y, 25, y + 27, 9, fill(col("#F2F4F8"))); rrect(cv, -25, y, 25, y + 27, 9, stroke(col("#AEB6C4"), 3))
    cv.restore()


PROPS = {"bucket_reach": _bucket, "packed_bag": _packed, "spine_bag": _spine}
EVENTS = {"bucket_reach": lambda p: [(p.get("near", 3), "swish", p.get("x", 540))],
          "packed_bag": lambda p: [(p.get("load", .8) + i * .28, "pop", p.get("x", 540)) for i in range(4)],
          "spine_bag": lambda p: [(p.get("on", .6), "swish", p.get("x", 540))]}
