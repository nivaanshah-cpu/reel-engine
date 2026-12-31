"""A rubber band standing next to a height scale: pulled longer, let go, back to the same mark.
{"type": "stretch_band", "x": 690, "y": 1400, "pull": [0.5, 1.8], "release": 3.0}   y = the ground"""
import math
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth


def _draw(cv, p, t, sc, W, H):
    h0, h1 = p.get("h0", 230), p.get("h1", 430); a, b = p.get("pull", [0.5, 1.8]); r = p.get("release", 3.0)
    h = h0 + (h1 - h0) * smooth(clamp((t - a) / max(0.01, b - a)))
    if t > r:   # snaps back and settles on the old mark
        u = t - r; h = h0 + (h1 - h0) * math.exp(-7 * u) * math.cos(17 * u)
    hw = 74 * (h0 / max(h, 120)) ** 0.45
    cv.save(); cv.translate(p.get("x", W / 2), p.get("y", 1400)); cv.scale(sc, sc)
    oval(cv, 0, 6, 190, 20, fill(col("#000000", 90), blur=10))
    rx = 170   # height scale
    rrect(cv, rx - 26, -h1 - 40, rx + 26, 0, 12, fill(col("#D5DAE3")))
    for i in range(int((h1 + 20) // 36) + 1):
        lin(cv, rx - 26, -10 - i * 36, rx - (0 if i % 2 else -10), -10 - i * 36, stroke(col("#000078"), 5))
    lin(cv, -150, -h0, rx + 26, -h0, skia.Paint(AntiAlias=True, Color=col("#FFC93C"), Style=skia.Paint.kStroke_Style, StrokeWidth=6,
                                              PathEffect=skia.DashPathEffect.Make([18, 14], 0)))
    band = skia.Rect.MakeLTRB(-hw, -h, hw, -12); rad = min(hw, h / 2)
    cv.drawRoundRect(band, rad, rad, stroke(col("#FF6B5B", 70), 52)); cv.drawRoundRect(band, rad, rad, stroke(col("#FF6B5B"), 30))
    cv.drawRoundRect(band.makeOffset(-5, -4), rad, rad, stroke(col("#FFB3A8"), 7))
    for y in (-h, -12): rrect(cv, -34, y - 20, 34, y + 20, 18, fill(col("#4FC3F7"))); rrect(cv, -34, y - 20, 34, y + 20, 18, stroke(col("#FFFFFF"), 4))
    if a < t < r:   # pull arrow
        y = -h - 44 - 8 * math.sin(t * 8)
        q = skia.Path(); q.moveTo(-30, y); q.lineTo(30, y); q.lineTo(0, y - 40); q.close(); cv.drawPath(q, fill(col("#3DDC97")))
    cv.restore()


PROPS = {"stretch_band": _draw}
EVENTS = {"stretch_band": lambda p: [(p.get("pull", [0.5])[0], "riser", p.get("x", 540)), (p.get("release", 3.0), "swish", p.get("x", 540))]}
