"""Props for tea with meals: iron from food rides the body's bus.
{"type": "iron_foods", "x": 680, "y": 1000, "at": [0.3, 1.2]}              dal and palak cards, each with iron friends
{"type": "iron_bus", "x": 660, "y": 1400, "board": 0.6}                    iron friends hop on the bus
{"type": "iron_bus", "x": 660, "y": 1400, "board": 0.4, "tea": 1.0, "leave": 3.6}   a cup of tea holds some back; the bus leaves without them"""
import math
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth

NAVY, CORAL, MINT, SKY, YEL, SIL = "#000078", "#FF6B5B", "#3DDC97", "#4FC3F7", "#FFC93C", "#D5DAE3"


def _iron(cv, x, y, r, sad=False, walk=0.0):
    for d in (-1, 1): lin(cv, x + d * r * .4, y + r * .8, x + d * r * .4 + 7 * math.sin(walk + d), y + r * 1.35, stroke(col("#7C2A22"), 8))
    oval(cv, x, y, r, r, fill(col("#E2533F"))); oval(cv, x - r * .3, y - r * .4, r * .3, r * .18, fill(col("#FFFFFF", 120)))
    for d in (-1, 1): oval(cv, x + d * r * .32, y - r * .02, r * .12, r * .17, fill(col("#1B1420")))
    a = skia.Path(); a.addArc(skia.Rect.MakeLTRB(x - r * .34, y + (r * .36 if sad else r * .05), x + r * .34, y + (r * .8 if sad else r * .6)), 200 if sad else 20, 140); cv.drawPath(a, stroke(col("#1B1420"), 4))


def _cup(cv, x, y, s, t):
    for i in (-1, 1):
        q = skia.Path(); q.moveTo(x + i * 20 * s, y - 74 * s); q.cubicTo(x + (i * 20 + 18 * math.sin(t * 2 + i)) * s, y - 100 * s, x + (i * 20 - 18) * s, y - 116 * s, x + i * 20 * s, y - 146 * s); cv.drawPath(q, stroke(col("#FFFFFF", 130), 8 * s))
    oval(cv, x + 76 * s, y - 8 * s, 30 * s, 32 * s, stroke(col("#FFFFFF"), 13 * s))
    q = skia.Path(); q.moveTo(x - 74 * s, y - 60 * s); q.lineTo(x + 74 * s, y - 60 * s); q.cubicTo(x + 74 * s, y + 40 * s, x + 46 * s, y + 66 * s, x, y + 66 * s); q.cubicTo(x - 46 * s, y + 66 * s, x - 74 * s, y + 40 * s, x - 74 * s, y - 60 * s); q.close()
    cv.drawPath(q, fill(col("#FFFFFF"))); oval(cv, x, y - 60 * s, 74 * s, 17 * s, fill(col("#FFFFFF"))); oval(cv, x, y - 58 * s, 62 * s, 12 * s, fill(col("#B5713A")))
    for d in (-1, 1): oval(cv, x + d * 24 * s, y - 8 * s, 6 * s, 9 * s, fill(col("#1B1420")))
    a = skia.Path(); a.addArc(skia.Rect.MakeLTRB(x - 20 * s, y, x + 20 * s, y + 28 * s), 20, 140); cv.drawPath(a, stroke(col("#1B1420"), 5 * s))


def _bus_body(cv, x, seats, t, move):
    from ..toon2d_props import font, draw_text
    y = -46 + (3 * math.sin(t * 24) if move else 0); oval(cv, x, 8, 215, 20, fill(col("#000000", 90), blur=10))
    rrect(cv, x - 205, y - 250, x + 205, y, 44, fill(col(YEL))); rrect(cv, x - 205, y - 78, x + 205, y - 58, 4, fill(col(NAVY)))
    for i in range(3):
        wx = x - 178 + i * 94; rrect(cv, wx, y - 218, wx + 82, y - 112, 16, fill(col("#BFEAFF")))
        if i < seats: _iron_face(cv, wx + 41, y - 156, 32)
    rrect(cv, x + 108, y - 218, x + 186, y - 8, 16, fill(col("#123A78")))   # open door
    draw_text(cv, "BODY BUS", x - 48, y - 20, font(36, "Poppins-Black.ttf"), col(NAVY))
    for d in (-120, 60): oval(cv, x + d, -30, 40, 40, fill(col("#10151F"))); oval(cv, x + d, -30, 17, 17, fill(col(SIL)))


def _iron_face(cv, x, y, r):
    oval(cv, x, y, r, r, fill(col("#E2533F")))
    for d in (-1, 1): oval(cv, x + d * r * .32, y - 2, 4, 6, fill(col("#1B1420")))
    a = skia.Path(); a.addArc(skia.Rect.MakeLTRB(x - 11, y + 1, x + 11, y + 18), 20, 140); cv.drawPath(a, stroke(col("#1B1420"), 4))


def _bus(cv, p, t, sc, W, H):
    b = p.get("board", .6); tea, lv = p.get("tea"), p.get("leave"); cv.save(); cv.translate(p.get("x", 660), p.get("y", 1400)); cv.scale(sc, sc)
    cv.clipRect(skia.Rect.MakeLTRB(-330, -700, 420, 60)); k = clamp((t - lv) / 1.1) if lv is not None else 0
    lin(cv, -320, 14, 330, 14, stroke(col(SIL, 120), 8)); bx = -100 - 620 * k * k; go = 1 if tea is not None else 3
    _bus_body(cv, bx, sum(t > b + i * .55 + .5 for i in range(go)), t, lv is not None and t > lv)
    for i in range(3):   # the queue walks left into the door
        u = smooth(clamp((t - b - i * .55) / .5)); x0 = 120 + i * 84
        if i < go:
            if u < 1: _iron(cv, x0 + (48 - x0) * u, -50 - 14 * abs(math.sin(u * 9)), 36, walk=t * 16 if u > 0 else 0)
    if tea is not None:
        h = smooth(clamp((t - tea) / .5)); cx = 205 + 260 * (1 - h); sad = lv is not None and t > lv + .3
        for i in range(2): _iron(cv, 130 + i * 150, -50, 36, sad=sad)
        if h > 0:
            _cup(cv, cx, -230, 1.15, t)
            for d in (-1, 1): lin(cv, cx + d * 62, -196, cx + d * 76, -94, stroke(col("#FFFFFF"), 15))   # its hands rest on them
    cv.restore()


def _foods(cv, p, t, sc, W, H):
    from ..toon2d_props import font, draw_text, pop
    for i, (name, c, at) in enumerate(zip(("DAL", "PALAK"), (YEL, MINT), p.get("at", [0, 0]))):
        a, z = pop(t, at)
        if a <= .01: continue
        q = skia.Paint(); q.setAlphaf(clamp(a)); cv.saveLayer(None, q); cv.translate(p.get("x", 680), p.get("y", 1000) + i * 215); cv.scale(z * sc, z * sc)
        rrect(cv, -280, -90, 280, 90, 34, fill(col("#0B0B6B"))); rrect(cv, -280, -90, 280, 90, 34, stroke(col(c), 7))
        if i == 0:
            b = skia.Path(); b.moveTo(-258, -18); b.cubicTo(-250, 66, -130, 66, -122, -18); b.close(); cv.drawPath(b, fill(col(SIL))); oval(cv, -190, -18, 68, 20, fill(col(YEL))); oval(cv, -190, -18, 68, 20, stroke(col("#8A93A3"), 5))
        else:
            for dx, r in ((-32, -28), (32, 28), (0, 0)):
                cv.save(); cv.translate(-190, 52); cv.rotate(r); l = skia.Path(); l.moveTo(0, 0); l.cubicTo(-46, -40, -34, -96, 0, -112); l.cubicTo(34, -96, 46, -40, 0, 0); cv.drawPath(l, fill(col("#1FA971" if dx else "#2FC987"))); lin(cv, 0, 6, 0, -84, stroke(col("#0E6B45"), 5)); cv.restore()
        draw_text(cv, name, -95, 18, font(50, "Poppins-Black.ttf"), col("#FFFFFF"), anchor="l")
        for n in range(2): _iron(cv, 158 + n * 72, -8 + 5 * math.sin(t * 5 + n + i), 30)
        cv.restore()


PROPS = {"iron_bus": _bus, "iron_foods": _foods}
EVENTS = {"iron_bus": lambda p: [(p.get("board", .6) + i * .55, "pop", 560) for i in range(1 if p.get("tea") is not None else 3)]
          + ([(p["tea"], "pop_big", 760)] if p.get("tea") is not None else []) + ([(p["leave"], "swish", 420)] if p.get("leave") is not None else []),
          "iron_foods": lambda p: [(a, "pop_big", 640) for a in p.get("at", [])]}
