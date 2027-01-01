"""Props for measuring height at home.
{"type": "phone_cover", "x": 690, "y": 1390, "off": 2.4}      a phone beside a scale; its cover slides off at "off" and it measures less
{"type": "shoes_off", "x": 690, "y": 1390, "off": 2.0}        a thick-soled shoe and a cap; both lift away at "off"
{"type": "book_mark", "x": 540, "y": 1440, "top": 900, "book": [2.0, 3.0], "mark": 4.5, "tape": [5.5, 6.8]}
    book lowered onto the head of the character standing at x, a wall mark under it, then a tape from the floor to the mark"""
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth

NAVY, CORAL, MINT, SKY, YEL, SIL = "#000078", "#FF6B5B", "#3DDC97", "#4FC3F7", "#FFC93C", "#D5DAE3"


def _span(cv, x, y0, y1, c):
    s = stroke(col(c), 9)
    lin(cv, x, y0, x, y1, s); lin(cv, x - 24, y0, x + 24, y0, s); lin(cv, x - 24, y1, x + 24, y1, s)


def _scale(cv, x, top, bot=0):
    rrect(cv, x - 28, top, x + 28, bot, 12, fill(col(SIL)))
    for i in range(int((bot - top - 16) // 30)):
        lin(cv, x - 28, bot - 14 - i * 30, x - (0 if i % 2 else -12), bot - 14 - i * 30, stroke(col(NAVY), 5))


def _phone(cv, p, t, sc, W, H):
    k = smooth(clamp((t - p.get("off", 2.4)) / 0.6)); cv.save(); cv.translate(p.get("x", 690), p.get("y", 1390)); cv.scale(sc, sc)
    oval(cv, 0, 8, 210, 20, fill(col("#000000", 90), blur=10))
    _scale(cv, 190, -590)
    if k < 1:   # chunky cover, slides up and away
        cv.save(); cv.translate(-150 * k, -120 * k); cv.rotate(-14 * k); q = skia.Paint(); q.setAlphaf(1 - k); cv.saveLayer(None, q)
        rrect(cv, -160, -520, 110, 0, 62, fill(col(CORAL))); rrect(cv, -160, -520, 110, 0, 62, stroke(col("#FFB3A8"), 7))
        cv.restore(); cv.restore()
    rrect(cv, -125, -480 + 40 * k, 75, -40 + 40 * k, 34, fill(col("#10151F")))
    rrect(cv, -110, -462 + 40 * k, 60, -58 + 40 * k, 22, fill(col(SKY)))
    oval(cv, -25, -260 + 40 * k, 46, 46, fill(col("#FFFFFF", 210)))
    for dx in (-16, 16): oval(cv, -25 + dx, -270 + 40 * k, 6, 9, fill(col(NAVY)))
    a = skia.Path(); a.addArc(skia.Rect.MakeLTRB(-47, -272 + 40 * k, -3, -236 + 40 * k), 20, 140); cv.drawPath(a, stroke(col(NAVY), 6))
    _span(cv, 136, -520 + 80 * k, 0, MINT if k > 0.5 else YEL)
    cv.restore()


def _shoes(cv, p, t, sc, W, H):
    k = smooth(clamp((t - p.get("off", 2.0)) / 0.6)); cv.save(); cv.translate(p.get("x", 690), p.get("y", 1390)); cv.scale(sc, sc)
    oval(cv, 0, 8, 210, 20, fill(col("#000000", 90), blur=10))
    _scale(cv, 190, -590)
    # cap
    cv.save(); cv.translate(-30, -400 - 46 * k); cv.rotate(-10 * k)
    c = skia.Path(); c.moveTo(-95, 0); c.cubicTo(-95, -120, 95, -120, 95, 0); c.close(); cv.drawPath(c, fill(col(SKY)))
    rrect(cv, 60, -16, 160, 6, 11, fill(col("#1E88C7"))); oval(cv, 0, -92, 12, 9, fill(col("#FFFFFF"))); cv.restore()
    # shoe
    cv.save(); cv.translate(-30, -46 * k); cv.rotate(-5 * k)
    s = skia.Path(); s.moveTo(-120, -62); s.lineTo(-120, -210); s.quadTo(-70, -232, -18, -210); s.quadTo(10, -140, 80, -128); s.quadTo(136, -116, 134, -62); s.close()
    cv.drawPath(s, fill(col(CORAL))); rrect(cv, -128, -70, 142, 0, 24, fill(col("#FFFFFF"))); lin(cv, -112, -30, 126, -30, stroke(col(SIL), 7))
    for i in range(3): lin(cv, -14 + i * 26, -196 + i * 24, -46 + i * 26, -170 + i * 24, stroke(col("#FFFFFF"), 9))
    cv.restore()
    if k > 0.5:   # cross-out ticks fade in: these don't count
        al = int(255 * (k - .5) * 2)
        for y in (-470, -170): lin(cv, -125, y - 62, 75, y + 62, stroke(col(YEL, al), 15)); lin(cv, 75, y - 62, -125, y + 62, stroke(col(YEL, al), 15))
    cv.restore()


def _book(cv, p, t, sc, W, H):
    x, y, top = p.get("x", 540), p.get("y", 1440), p.get("top", 900); b0, b1 = p.get("book", [2, 3]); m, tp = p.get("mark", 4.5), p.get("tape", [5.5, 6.8])
    sx = x + p.get("strip", 215)
    for r in range(8):   # wall: faint bricks on both sides of the child (never over them)
        for c in range(-4, 6):
            bx, yy = x + c * 104 + (52 if r % 2 else 0), y - 78 - r * 78
            if bx + 92 < x - 95 and bx > 50 or x + 95 < bx and bx + 92 < sx - 34 or bx > sx + 130 and bx < 960: rrect(cv, bx, yy, bx + 92, yy + 64, 9, stroke(col(SIL, 42), 4))
    cv.save(); cv.translate(sx, y); _scale(cv, 0, top - y - 90); cv.restore()
    k = smooth(clamp((t - b0) / max(.01, b1 - b0)))
    if t > b0 - 0.25:
        by = top - 230 * (1 - k); al = clamp((t - b0 + .25) / .25); q = skia.Paint(); q.setAlphaf(al); cv.saveLayer(None, q)
        rrect(cv, x - 110, by - 54, sx - 32, by, 9, fill(col("#8C2F4F"))); rrect(cv, x - 98, by - 43, sx - 32, by - 11, 4, fill(col("#FFF7E6")))
        lin(cv, x - 90, by - 27, sx - 42, by - 27, stroke(col("#D8CDB5"), 3)); rrect(cv, x - 110, by - 54, x - 86, by, 9, fill(col("#8C2F4F")))
        cv.restore()
    a = clamp((t - m) / .2)
    if a > 0: lin(cv, sx - 30, top, sx - 30 + 150 * a, top, stroke(col(CORAL), 12))
    g = smooth(clamp((t - tp[0]) / max(.01, tp[1] - tp[0])))
    if g > 0: _span(cv, sx + 78, y + (top - y) * g, y, YEL)


PROPS = {"phone_cover": _phone, "shoes_off": _shoes, "book_mark": _book}
EVENTS = {"phone_cover": lambda p: [(p.get("off", 2.4), "swish", p.get("x", 540))],
          "shoes_off": lambda p: [(p.get("t0", 0), "pop", p.get("x", 540)), (p.get("off", 2.0), "swish", p.get("x", 540))],
          "book_mark": lambda p: [(p.get("book", [2])[0], "swish", p.get("x", 540)), (p.get("mark", 4.5), "pop", p.get("x", 540)), (p.get("tape", [5.5])[0], "riser", p.get("x", 540))]}
