"""Protein as toy blocks (Growth Works protein quiz).
{"type": "toy_blocks", "x": 690, "y": 1405, "build": [0.4, 4.6], "swap": 6.0}    blocks join into a little figure,
    then one worn block is swapped for a new one at "swap".   y = the ground
{"type": "protein_plates", "x": 680, "y": 880, "at": [0.3, 1.6, 2.9]}            dal / anda / doodh-dahi-paneer cards"""
import math
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp

C = {"r": "#FF6B5B", "g": "#3DDC97", "b": "#4FC3F7", "y": "#FFC93C", "l": "#B38CFF"}
#      col, row (0 = ground), colour; built bottom to top
FIG = [(-1, 0, "b"), (1, 0, "b"), (-1, 1, "l"), (1, 1, "l"), (-1, 2, "y"), (0, 2, "g"), (1, 2, "y"),
       (-1, 3, "g"), (0, 3, "r"), (1, 3, "g"), (-2, 3, "b"), (2, 3, "b"), (0, 4, "y")]
WORN = 8


def _block(cv, x, y, s, c, worn=False):
    k = s / 2 - 2
    rrect(cv, x - k, y - k, x + k, y + k, 13, fill(col(c)))
    rrect(cv, x - k + 7, y - k + 6, x + k - 7, y - k + 17, 6, fill(col("#FFFFFF", 110)))
    rrect(cv, x - k, y - k, x + k, y + k, 13, stroke(col("#00004F"), 4))
    if worn:
        q = skia.Path(); q.moveTo(x - 6, y - k); q.lineTo(x + 8, y - 12); q.lineTo(x - 10, y + 6); q.lineTo(x + 5, y + k)
        cv.drawPath(q, stroke(col("#00004F"), 5))


def _toy(cv, p, t, sc, W, H):
    s = p.get("size", 92); a, b = p.get("build", [0.4, 4.0]); sw = p.get("swap"); n = len(FIG)
    cv.save(); cv.translate(p.get("x", W / 2), p.get("y", 1400)); cv.scale(sc, sc)
    oval(cv, 0, 6, s * 2.2, 20, fill(col("#000000", 90), blur=10))
    for i, (cx, r, c) in enumerate(FIG):
        t0 = a + (b - a) * i / n; k = clamp((t - t0) / 0.3)
        if k <= 0: continue
        x, y = cx * s, -s / 2 - r * s; drop = -260 * (1 - k) ** 2; hexc = C[c]; worn = False
        if i == WORN and sw is not None:
            if t < sw: worn = t > sw - 1.0; hexc = "#8A93A3" if worn else hexc
            else:
                u = clamp((t - sw) / 0.35); x += 300 * (1 - u) ** 2
                oval(cv, 0, y, s * 0.95, s * 0.95, fill(col("#FFFFFF", int(150 * clamp(1.4 - (t - sw)))), blur=20))
        cv.save(); cv.translate(0, drop); _block(cv, x, y, s, hexc, worn)
        if i == n - 1:   # the head block smiles
            for e in (-15, 15): oval(cv, x + e, y + 2, 6, 8, fill(col("#00004F")))
            cv.drawArc(skia.Rect.MakeLTRB(x - 17, y + 2, x + 17, y + 30), 20, 140, False, stroke(col("#00004F"), 5))
        cv.restore()
    cv.restore()


def _food(cv, kind):
    if kind == "dal":
        oval(cv, 0, -10, 58, 18, fill(col("#FFC93C"))); q = skia.Path(); q.moveTo(-62, -10); q.quadTo(-50, 50, 0, 50); q.quadTo(50, 50, 62, -10)
        q.quadTo(0, 22, -62, -10); q.close(); cv.drawPath(q, fill(col("#D5DAE3"))); oval(cv, 0, -10, 60, 19, stroke(col("#8A93A3"), 5))
        for x, y in ((-24, -13), (4, -5), (26, -14)): oval(cv, x, y, 7, 4, fill(col("#1FA971")))
    elif kind == "anda":
        oval(cv, -4, 4, 56, 42, fill(col("#FFFFFF"))); oval(cv, 22, 16, 34, 26, fill(col("#FFFFFF"))); oval(cv, -6, 0, 22, 20, fill(col("#FFB020"))); oval(cv, -12, -6, 7, 5, fill(col("#FFE9A8")))
    else:   # glass of milk + paneer cube
        q = skia.Path(); q.moveTo(-58, -48); q.lineTo(2, -48); q.lineTo(-6, 48); q.lineTo(-50, 48); q.close()
        cv.drawPath(q, fill(col("#4FC3F7", 90))); m = skia.Path(); m.moveTo(-55, -26); m.lineTo(-1, -26); m.lineTo(-7, 45); m.lineTo(-49, 45); m.close()
        cv.drawPath(m, fill(col("#FFFFFF"))); cv.drawPath(q, stroke(col("#D5DAE3"), 5)); rrect(cv, 12, 4, 58, 48, 8, fill(col("#FFF6E0"))); rrect(cv, 12, 4, 58, 48, 8, stroke(col("#E3D3A8"), 4))


def _plates(cv, p, t, sc, W, H):
    from ..toon2d_props import font, draw_text, pop
    rows = [("dal", "DAL", C["r"]), ("anda", "ANDA", C["b"]), ("milk", "DOODH, DAHI, PANEER", C["g"])]
    for i, ((kind, name, c), at) in enumerate(zip(rows, p.get("at", [0, 0, 0]))):
        al, z = pop(t, at)
        if al <= 0.01: continue
        layer = skia.Paint(); layer.setAlphaf(clamp(al)); cv.saveLayer(None, layer)
        cv.translate(p.get("x", W / 2), p.get("y", 880) + i * 165); cv.scale(z * sc, z * sc)
        rrect(cv, -280, -72, 280, 72, 30, fill(col("#0B0B6B"))); rrect(cv, -280, -72, 280, 72, 30, stroke(col(c), 7))
        cv.save(); cv.translate(-200, 0); _food(cv, kind); cv.restore()
        two = name.split(", "); f = font(46 if len(two) == 1 else 34, "Poppins-Black.ttf")
        ls = [name] if len(two) == 1 else [", ".join(two[:2]) + ",", two[2]]
        for j, s in enumerate(ls): draw_text(cv, s, -115, 16 if len(ls) == 1 else -8 + j * 42, f, col("#FFFFFF"), anchor="l")
        cv.save(); cv.translate(0, 5 * math.sin(t * 4 + i)); _block(cv, 228, 0, 58, c); cv.restore()
        cv.restore()


PROPS = {"toy_blocks": _toy, "protein_plates": _plates}
EVENTS = {"toy_blocks": lambda p: [(p.get("build", [0.4])[0] + (p["build"][1] - p["build"][0]) * i / len(FIG) + 0.25, "pop", p.get("x", 540)) for i in range(0, len(FIG), 2)]
          + ([(p["swap"], "pop_big", p.get("x", 540))] if p.get("swap") else []),
          "protein_plates": lambda p: [(a, "pop_big", p.get("x", 540)) for a in p.get("at", [])]}
