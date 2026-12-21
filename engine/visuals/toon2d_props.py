"""Explainer-style overlays for toon2d (the 'stage' look): pill labels, big numbers, a fill meter
("Neend Bank"), icon circles, stat cards, a people grid ("6 / 10"), a height ruler, an age slider,
a corner badge, and word-by-word captions at the top. All vector, animated by time.

A scene lists them in "props":
  {"type": "pill", "text": "UMAR 9", "x": 540, "y": 520, "color": "#2F6FEB", "t0": 0.4, "t1": null}
  {"type": "big", "text": "9-12 GHANTE", "y": 1250, "color": "#FFC531", "size": 120}
  {"type": "meter", "label": "NEEND BANK", "x": 800, "y": 900, "v0": 0.2, "v1": 0.85, "ramp": [0.5, 2.0]}
  {"type": "icon", "icon": "moon|phone|book|clock|plate|bone|drop|sun|bag|tv|ball|heart|eye|carrot", "label": "NEEND", "x": 220, "y": 700, "ring": "#9B8CFF"}
  {"type": "stat", "value": "80%", "label": "GENES", "x": 300, "y": 700, "color": "#FFFFFF"}
  {"type": "grid", "n": 10, "hi": 6, "x": 540, "y": 900, "color": "#E5484D"}
  {"type": "ruler", "x": 760, "y0": 1420, "y1": 900, "mark": 0.45, "text": "137 cm"}
  {"type": "slider", "from": 6, "to": 24, "v0": 9, "v1": 9, "y": 1560}
  {"type": "badge", "text": "SAVE"}  or  {"type": "badge", "lines": ["2 CHEEZEIN", "LAST MEIN"], "unlock_at": 3.0}
  {"type": "chapter", "n": 2, "text": "DELIVERY", "y": 560}           numbered chapter pill
  {"type": "source", "text": "NIH ODS, Calcium fact sheet"}            on-screen source tag (bottom-left)
  {"type": "stamp", "lines": ["CALCIUM + DHOOP", "= TEAM HADDI"], "angle": -6}   tilted lime payoff stamp
  {"type": "cta", "text": "COMMENT KAREIN", "keyword": "VITAMIN"}       auto-DM comment call to action
  {"type": "question", "lines": ["DAL PAR NIMBU", "KYUN?"], "hi": ["NIMBU"], "y": 520}   big bold question hook
  {"type": "xray", "x": 540, "y": 1180, "r": 230, "inside": "blood|bone|milk", "props": [...]}   x-ray lens with workers inside
  {"type": "worker", "role": "calcium", ...} / {"type": "bone_site", ...}   see toon2d_workers.py
Times are scene-relative. x/y are in the 1080x1920 frame (props are drawn after the camera, so they
stay put while the camera moves).
"""
import functools, math
from pathlib import Path
import skia

from .toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth

FONT_DIRS = [Path(__file__).resolve().parents[2] / "vendor/fonts", Path(__file__).resolve().parents[2] / "assets/fonts"]


@functools.lru_cache(None)
def typeface(name="Poppins-ExtraBold.ttf"):
    for d in FONT_DIRS:
        p = d / name
        if p.exists():
            return skia.Typeface.MakeFromFile(str(p))
    return skia.Typeface.MakeDefault()


def font(size, name="Poppins-ExtraBold.ttf"):
    f = skia.Font(typeface(name), size); f.setEdging(skia.Font.Edging.kAntiAlias); return f


def text_w(s, f): return f.measureText(s)


def draw_text(cv, s, x, y, f, color, anchor="c", alpha=255):
    w = text_w(s, f)
    x0 = x - w / 2 if anchor == "c" else (x - w if anchor == "r" else x)
    cv.drawString(s, x0, y, f, fill(color if alpha == 255 else skia.ColorSetA(color, alpha)))
    return w


def pop(t, t0, t1=None, d=0.28):
    """(alpha 0..1, scale) with a back-out pop in and a quick fade out."""
    if t < t0: return 0.0, 0.8
    k = clamp((t - t0) / d); s = 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2 if k < 1 else 1.0
    a = k
    if t1 is not None and t > t1:
        a *= 1 - clamp((t - t1) / 0.2)
    return a, 0.85 + 0.15 * s


def _with(cv, x, y, sc, fn):
    cv.save(); cv.translate(x, y); cv.scale(sc, sc); fn(); cv.restore()


def _alpha_layer(cv, a):
    p = skia.Paint(); p.setAlphaf(clamp(a)); cv.saveLayer(None, p)


# ------------------------------------------------------------- icons (drawn in a 100x100 box, centre 0,0)

def icon(cv, name, c):
    f = fill(c); s = stroke(c, 7)
    if name == "moon":
        p = skia.Path(); p.addCircle(0, 0, 30)
        q = skia.Path(); q.addCircle(14, -10, 26)
        cv.drawPath(skia.Op(p, q, skia.PathOp.kDifference_PathOp), f)
        for (x, y) in [(22, -26), (30, 10)]:
            oval(cv, x, y, 3, 3, f)
    elif name == "sun":
        oval(cv, 0, 0, 18, 18, f)
        for i in range(8):
            a = i * math.pi / 4; lin(cv, 26 * math.cos(a), 26 * math.sin(a), 36 * math.cos(a), 36 * math.sin(a), s)
    elif name == "phone":
        rrect(cv, -18, -32, 18, 32, 7, s); lin(cv, -6, 24, 6, 24, stroke(c, 5))
    elif name == "tv":
        rrect(cv, -32, -22, 32, 20, 6, s); lin(cv, -10, 30, 10, 30, s)
    elif name == "book":
        p = skia.Path(); p.moveTo(0, -18); p.quadTo(-16, -26, -32, -20); p.lineTo(-32, 24); p.quadTo(-16, 18, 0, 26)
        p.quadTo(16, 18, 32, 24); p.lineTo(32, -20); p.quadTo(16, -26, 0, -18); p.close()
        cv.drawPath(p, s); lin(cv, 0, -18, 0, 26, stroke(c, 5))
    elif name == "clock":
        oval(cv, 0, 0, 30, 30, s); lin(cv, 0, 0, 0, -18, stroke(c, 6)); lin(cv, 0, 0, 13, 6, stroke(c, 6))
    elif name == "plate":
        oval(cv, 0, 4, 34, 14, s); p = skia.Path(); p.moveTo(-22, 0); p.quadTo(0, -34, 22, 0); p.close(); cv.drawPath(p, f)
    elif name == "bone":
        rrect(cv, -22, -6, 22, 6, 6, f)
        for x in (-22, 22):
            for y in (-8, 8): oval(cv, x, y, 9, 9, f)
    elif name == "drop":
        p = skia.Path(); p.moveTo(0, -32); p.cubicTo(18, -8, 26, 6, 0, 30); p.cubicTo(-26, 6, -18, -8, 0, -32); cv.drawPath(p, f)
    elif name == "bag":
        rrect(cv, -24, -16, 24, 30, 10, s); p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-12, -32, 12, -8), 180, 180); cv.drawPath(p, s)
        lin(cv, -24, 4, 24, 4, stroke(c, 5))
    elif name == "ball":
        oval(cv, 0, 0, 28, 28, s); lin(cv, -28, 0, 28, 0, stroke(c, 5)); p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-14, -28, 14, 28), 90, 180); cv.drawPath(p, stroke(c, 5))
    elif name == "heart":
        p = skia.Path(); p.moveTo(0, 26); p.cubicTo(-40, -2, -18, -38, 0, -14); p.cubicTo(18, -38, 40, -2, 0, 26); cv.drawPath(p, f)
    elif name == "eye":
        p = skia.Path(); p.moveTo(-36, 0); p.quadTo(0, -34, 36, 0); p.quadTo(0, 34, -36, 0); p.close()
        cv.drawPath(p, s); oval(cv, 0, 0, 12, 12, f)
    elif name == "carrot":
        p = skia.Path(); p.moveTo(-12, -14); p.lineTo(12, -14); p.lineTo(0, 32); p.close(); cv.drawPath(p, f)
        for dx in (-8, 0, 8): lin(cv, 0, -16, dx, -32, stroke(c, 5))
    elif name == "lock":
        rrect(cv, -20, -4, 20, 26, 5, s); p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-12, -24, 12, 4), 180, 180); cv.drawPath(p, s)
    else:
        oval(cv, 0, 0, 20, 20, f)


# ------------------------------------------------------------- props

def draw_props(cv, props, t, W, H):
    for p in props or []:
        k = p.get("type"); a, sc = pop(t, p.get("t0", 0.0), p.get("t1"))
        if a <= 0.01:
            continue
        _alpha_layer(cv, a)
        fn = PROPS.get(k)
        if fn:
            fn(cv, p, t, sc, W, H)
        cv.restore()


def _pill(cv, p, t, sc, W, H):
    f = font(p.get("size", 44)); txt = p["text"]; w = text_w(txt, f) + 56; h = p.get("size", 44) * 1.55
    x, y = p.get("x", W / 2), p.get("y", 520); c = col(p.get("color", "#2F6FEB"))
    def d():
        rrect(cv, -w / 2, -h / 2, w / 2, h / 2, 14, fill(c))
        draw_text(cv, txt, 0, h * 0.18 + 2, f, col(p.get("text_color", "#FFFFFF")))
    _with(cv, x, y, sc, d)


def _big(cv, p, t, sc, W, H):
    size = p.get("size", 120); f = font(size, "Poppins-Black.ttf")
    x, y = p.get("x", W / 2), p.get("y", 1250)
    def d():
        draw_text(cv, p["text"], 4, 6, f, col("#000000", 120))
        draw_text(cv, p["text"], 0, 0, f, col(p.get("color", "#FFC531")))
    _with(cv, x, y, sc, d)


def _meter(cv, p, t, sc, W, H):
    x, y = p.get("x", 790), p.get("y", 900); w, h = p.get("w", 270), p.get("h", 380)
    r0, r1 = p.get("ramp", [p.get("t0", 0) + 0.4, p.get("t0", 0) + 1.8])
    v = p.get("v0", 0.2) + (p.get("v1", 0.8) - p.get("v0", 0.2)) * smooth((t - r0) / max(0.01, r1 - r0))
    c = col(p.get("color", "#3E7BFA")); bad = v < p.get("warn_below", -1)
    fc = col("#E5484D") if bad else col(p.get("fill", "#5B8CFF"))
    def d():
        oval(cv, 0, 0, w * 0.75, h * 0.6, fill(skia.ColorSetA(c, 50), blur=40))
        rrect(cv, -w / 2, -h / 2, w / 2, h / 2, 26, fill(col("#16233F")))
        rrect(cv, -w / 2, -h / 2, w / 2, h / 2, 26, stroke(c, 7))
        rrect(cv, -w * 0.18, -h / 2 - 16, w * 0.18, -h / 2 + 4, 8, fill(col("#0E1526")))
        f = font(34); draw_text(cv, p.get("label", ""), 0, -h / 2 + 52, f, col("#DDE6FF"))
        ix0, iy0, ix1, iy1 = -w / 2 + 26, -h / 2 + 76, w / 2 - 26, h / 2 - 26
        rrect(cv, ix0, iy0, ix1, iy1, 14, fill(col("#0B1222")))
        fy = iy1 - (iy1 - iy0) * clamp(v)
        cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(ix0, iy0, ix1, iy1), 14, 14), doAntiAlias=True)
        wave = skia.Path(); wave.moveTo(ix0, fy)
        for i in range(21):
            xx = ix0 + (ix1 - ix0) * i / 20; wave.lineTo(xx, fy + 5 * math.sin(i * 0.9 + t * 4))
        wave.lineTo(ix1, iy1); wave.lineTo(ix0, iy1); wave.close()
        cv.drawPath(wave, fill(fc))
        cv.restore()
        if p.get("show_pct", True):
            draw_text(cv, f"{int(round(v * 100))}%", 0, (fy + iy1) / 2 + 16 if v > 0.18 else fy - 14, font(44), col("#FFFFFF"))
    _with(cv, x, y, sc, d)


def _icon(cv, p, t, sc, W, H):
    x, y = p.get("x", 220), p.get("y", 700); r = p.get("r", 70); ring = col(p.get("ring", "#9B8CFF"))
    def d():
        oval(cv, 0, 0, r * 1.3, r * 1.3, fill(skia.ColorSetA(ring, 60), blur=24))
        oval(cv, 0, 0, r, r, fill(col("#141A2B"))); oval(cv, 0, 0, r, r, stroke(ring, 6))
        cv.save(); cv.scale(r / 55, r / 55); icon(cv, p.get("icon", "moon"), col(p.get("icon_color", "#FFD66B"))); cv.restore()
        if p.get("label"):
            f = font(30); w = text_w(p["label"], f) + 30
            rrect(cv, -w / 2, r + 14, w / 2, r + 58, 10, fill(col("#0E1322")))
            draw_text(cv, p["label"], 0, r + 47, f, col("#FFFFFF"))
        if p.get("cross"):
            lin(cv, -r * 0.8, -r * 0.8, r * 0.8, r * 0.8, stroke(col("#E5484D"), 10))
    _with(cv, x, y, sc, d)


def _stat(cv, p, t, sc, W, H):
    x, y = p.get("x", 300), p.get("y", 700)
    def d():
        fv, fl = font(78, "Poppins-Black.ttf"), font(26)
        w = max(text_w(p["value"], fv), text_w(p.get("label", ""), fl)) + 60
        rrect(cv, -w / 2, -70, w / 2, 70, 18, fill(col("#10151F")))
        rrect(cv, -w / 2, -70, w / 2, 70, 18, stroke(col(p.get("color", "#FFFFFF"), 160), 4))
        draw_text(cv, p.get("label", ""), 0, -34, fl, col("#AEB7C8"))
        draw_text(cv, p["value"], 0, 48, fv, col(p.get("color", "#FFFFFF")))
    _with(cv, x, y, sc, d)


def _grid(cv, p, t, sc, W, H):
    n, hi = p.get("n", 10), p.get("hi", 6); cols = p.get("cols", 5); x, y = p.get("x", W / 2), p.get("y", 900)
    hc = col(p.get("color", "#E5484D")); step = p.get("step", 150)
    def d():
        for i in range(n):
            cx = (i % cols - (cols - 1) / 2) * step; cy = (i // cols) * step * 1.25
            k = clamp((t - p.get("t0", 0) - 0.08 * i) / 0.25)
            on = i < hi
            if on:
                oval(cv, cx, cy, 62 * k, 62 * k, fill(skia.ColorSetA(hc, 110)))
            c = col("#E8E8E8") if not on else col("#FFFFFF")
            oval(cv, cx, cy - 30, 14, 14, fill(c)); rrect(cv, cx - 16, cy - 14, cx + 16, cy + 28, 8, fill(hc if on else col("#3E6BE0")))
            lin(cv, cx - 7, cy + 28, cx - 7, cy + 48, stroke(col("#1E2A44"), 9)); lin(cv, cx + 7, cy + 28, cx + 7, cy + 48, stroke(col("#1E2A44"), 9))
    _with(cv, x, y, sc, d)


def _ruler(cv, p, t, sc, W, H):
    x, y0, y1 = p.get("x", 760), p.get("y0", 1420), p.get("y1", 880)
    m = p.get("mark", 0.5) * smooth((t - p.get("t0", 0)) / 0.8)
    ym = y0 + (y1 - y0) * m
    s = stroke(col("#C9D1E0"), 4)
    lin(cv, x, y0, x, y1, s)
    for i in range(21):
        yy = y0 + (y1 - y0) * i / 20; lin(cv, x - (22 if i % 5 == 0 else 12), yy, x, yy, s)
    dash = stroke(col("#E8E84A"), 4)
    for xx in range(int(x - 320), int(x - 20), 26):
        lin(cv, xx, ym, xx + 14, ym, dash)
    if p.get("text"):
        draw_text(cv, p["text"], x + 24, ym + 12, font(34), col("#E8E84A"), anchor="l")


def _slider(cv, p, t, sc, W, H):
    a, b = p.get("from", 6), p.get("to", 24); y = p.get("y", 1560); x0, x1 = 140, W - 140
    v = p.get("v0", a) + (p.get("v1", a) - p.get("v0", a)) * smooth((t - p.get("ramp_t0", p.get("t0", 0) + 0.3)) / p.get("ramp_d", 1.5))
    lin(cv, x0, y, x1, y, stroke(col("#3A4256"), 10))
    xv = x0 + (x1 - x0) * (v - a) / (b - a)
    lin(cv, x0, y, xv, y, stroke(col("#5B8CFF"), 10))
    f = font(26)
    for k in range(int(a), int(b) + 1, max(1, int((b - a) / 9))):
        xx = x0 + (x1 - x0) * (k - a) / (b - a); draw_text(cv, str(k), xx, y + 48, f, col("#8B93A7"))
    oval(cv, xv, y, 20, 20, fill(col("#D6F04A")))
    draw_text(cv, f"UMAR {int(round(v))}", xv, y - 34, font(30), col("#FFFFFF"))


def _badge(cv, p, t, sc, W, H):
    """Corner lock/save badge. "lines": ["2 CHEEZEIN", "LAST MEIN"] gives the open-loop version; with
    "unlock_at" (scene seconds) the lock pops open when the promised payoff starts."""
    f = font(p.get("size", 26)); lines = p.get("lines") or [p.get("text", "SAVE")]
    w = max(96, max(text_w(s, f) for s in lines) + 36); lh = p.get("size", 26) * 1.2
    x, y = p.get("x", W - 30 - w / 2), p.get("y", 300)
    c = col(p.get("color", "#B8F03C")); h2 = 40 + lh * len(lines) / 2
    wob = 3 * math.sin(t * 2.2) if p.get("wobble", True) else 0
    cv.save(); cv.rotate(0); cv.translate(0, wob)
    rrect(cv, x - w / 2, y - h2 - 10, x + w / 2, y + h2, 12, fill(col("#0D1410", 235)))
    rrect(cv, x - w / 2, y - h2 - 10, x + w / 2, y + h2, 12, stroke(c, 4))
    opened = p.get("unlock_at") is not None and t >= p["unlock_at"]
    cv.save(); cv.translate(x, y - h2 + 26); cv.scale(0.6, 0.6)
    if p.get("unlock_at") is not None and t >= p["unlock_at"]:
        from .toon2d import ease_out_back
        k = ease_out_back(clamp((t - p["unlock_at"]) / 0.35), 3.0); cv.translate(0, -10 * k); cv.rotate(-18 * k)
    icon(cv, p.get("icon", "lock"), c); cv.restore()
    for i, s in enumerate(lines):
        draw_text(cv, s, x, y - h2 + 74 + i * lh, f, c)
    cv.restore()


def _chapter(cv, p, t, sc, W, H):
    """Numbered chapter pill ("1  BUILDER"), left-aligned like the reference reels."""
    n = str(p.get("n", 1)); txt = p.get("text", ""); f = font(p.get("size", 40)); fn = font(p.get("size", 40), "Poppins-Black.ttf")
    h = p.get("size", 40) * 1.6; x, y = p.get("x", 70), p.get("y", 560)
    wn = h; wt = text_w(txt, f) + 44
    def d():
        rrect(cv, 0, -h / 2, wn + wt, h / 2, 14, fill(col(p.get("color", "#2F4FD8"))))
        rrect(cv, 0, -h / 2, wn, h / 2, 14, fill(col(p.get("num_color", "#C6F432"))))
        draw_text(cv, n, wn / 2, h * 0.2 + 2, fn, col("#10151F"))
        draw_text(cv, txt, wn + 22, h * 0.2 + 2, f, col("#FFFFFF"), anchor="l")
    _with(cv, x, y, sc, d)


def _source(cv, p, t, sc, W, H):
    """Small on-screen source tag, bottom-left above Instagram's caption area."""
    f = font(p.get("size", 26), "Poppins-SemiBold.ttf"); txt = "Source: " + p["text"] if not p["text"].lower().startswith("source") else p["text"]
    w = text_w(txt, f) + 40; x, y = p.get("x", 70), p.get("y", H - 440)
    rrect(cv, x, y - 24, x + w, y + 22, 10, fill(col("#000000", 120)))
    draw_text(cv, txt, x + 20, y + 9, f, col("#C9D1E0"), anchor="l")


def _stamp(cv, p, t, sc, W, H):
    """Tilted lime stamp line for the payoff ("Thoda zor = strong haddi"): slams in from big to size."""
    t0 = p.get("t0", 0); k = clamp((t - t0) / 0.22); z = 1.9 - 0.9 * smooth(k)
    shake = 6 * math.sin((t - t0) * 60) * (1 - clamp((t - t0 - 0.22) / 0.25)) if k >= 1 else 0
    lines = p.get("lines") or [p.get("text", "")]; f = font(p.get("size", 64), "Poppins-Black.ttf"); lh = p.get("size", 64) * 1.12
    w = max(text_w(s, f) for s in lines) + 70; h = lh * len(lines) + 40
    x, y = p.get("x", W / 2), p.get("y", 760)
    cv.save(); cv.translate(x + shake, y); cv.rotate(p.get("angle", -6)); cv.scale(z, z)
    rrect(cv, -w / 2 + 8, -h / 2 + 10, w / 2 + 8, h / 2 + 10, 12, fill(col("#000000", 90)))
    rrect(cv, -w / 2, -h / 2, w / 2, h / 2, 12, fill(col(p.get("color", "#C6F432"))))
    rrect(cv, -w / 2 + 10, -h / 2 + 10, w / 2 - 10, h / 2 - 10, 8, stroke(col(p.get("ink", "#10151F"), 120), 3))
    for i, s in enumerate(lines):
        draw_text(cv, s, 0, -h / 2 + 20 + lh * (i + 0.78), f, col(p.get("ink", "#10151F")))
    cv.restore()


def _cta(cv, p, t, sc, W, H):
    """'COMMENT KAREIN: VITAMIN' auto-DM call to action: red pill with a pulsing speech bubble."""
    f = font(p.get("size", 46)); txt = p.get("text", "COMMENT"); kw = p.get("keyword", "")
    fk = font(p.get("size", 46), "Poppins-Black.ttf")
    w = text_w(txt, f) + (text_w(kw, fk) + 50 if kw else 0) + 150; h = p.get("size", 46) * 1.9
    x, y = p.get("x", W / 2), p.get("y", 1640); pulse = 1 + 0.035 * math.sin(t * 6)
    def d():
        rrect(cv, -w / 2, -h / 2, w / 2, h / 2, h / 2, fill(col(p.get("color", "#E0303F"))))
        bx = -w / 2 + 62
        rrect(cv, bx - 30, -24, bx + 30, 18, 10, fill(col("#FFFFFF")))
        q = skia.Path(); q.moveTo(bx - 14, 16); q.lineTo(bx - 22, 34); q.lineTo(bx + 2, 16); q.close(); cv.drawPath(q, fill(col("#FFFFFF")))
        xx = bx + 50; draw_text(cv, txt, xx, h * 0.17, f, col("#FFFFFF"), anchor="l"); xx += text_w(txt, f) + 16
        if kw:
            kwW = text_w(kw, fk) + 30
            rrect(cv, xx, -h / 2 + 14, xx + kwW, h / 2 - 14, 12, fill(col("#FFFFFF")))
            draw_text(cv, kw, xx + 15, h * 0.17, fk, col(p.get("color", "#E0303F")), anchor="l")
    _with(cv, x, y, sc * pulse, d)


PROPS = {"pill": _pill, "big": _big, "meter": _meter, "icon": _icon, "stat": _stat, "grid": _grid,
         "ruler": _ruler, "slider": _slider, "badge": _badge, "chapter": _chapter, "source": _source,
         "stamp": _stamp, "cta": _cta}

def _question(cv, p, t, sc, W, H):
    """Big bold question hook (science-explainer style): words drop in one by one, key words in yellow,
    then the block holds. "lines": ["DAL PAR NIMBU", "KYUN NICHODTE", "HAIN?"], "hi": ["NIMBU"]."""
    lines = p.get("lines") or [p.get("text", "")]; size = p.get("size", 104)
    f = font(size, "Poppins-Black.ttf")
    widest = max(text_w(ln, f) + size * 0.3 for ln in lines)
    if widest > W - 140:   # auto-fit: keep every line inside the frame with a margin
        size = size * (W - 140) / widest; f = font(size, "Poppins-Black.ttf")
    lh = size * 1.08; y0 = p.get("y", 520); t0 = p.get("t0", 0)
    step = p.get("word_step", 0.12); hi = {w.upper().strip("?!.,") for w in p.get("hi", [])}
    k = 0
    for i, ln in enumerate(lines):
        words = ln.split(); sp = size * 0.28
        total = sum(text_w(w, f) for w in words) + sp * (len(words) - 1)
        x = W / 2 - total / 2; y = y0 + i * lh
        for w in words:
            a = clamp((t - t0 - k * step) / 0.16); k += 1
            if a > 0:
                ww = text_w(w, f); z = 1.35 - 0.35 * smooth(a)
                cv.save(); cv.translate(x + ww / 2, y - size * 0.35); cv.scale(z, z); cv.translate(-(x + ww / 2), -(y - size * 0.35))
                c = col(p.get("hi_color", "#FFD23F")) if w.upper().strip("?!.,") in hi else col(p.get("color", "#FFFFFF"))
                sh = stroke(col("#000000", int(200 * a)), size * 0.16); sh.setStrokeJoin(skia.Paint.kRound_Join)
                cv.drawString(w, x, y, f, sh)
                cv.drawString(w, x, y, f, fill(skia.ColorSetA(c, int(255 * a))))
                cv.restore()
            x += text_w(w, f) + sp


def _xray(cv, p, t, sc, W, H):
    """X-ray lens over the character's body: a glowing ring, a cut-away inside ("blood" vessel with
    flowing cells, or "bone"), a scan line, and its own props (e.g. workers) drawn clipped inside.
    {"type": "xray", "x": 540, "y": 1180, "r": 230, "inside": "blood", "props": [{worker...}]}"""
    x, y, r = p.get("x", W / 2), p.get("y", 1180), p.get("r", 230) * sc
    ring = col(p.get("ring", "#5CF2C8"))
    oval(cv, x, y, r * 1.25, r * 1.25, fill(skia.ColorSetA(ring, 50), blur=40))
    cv.save(); clip = skia.Path(); clip.addCircle(x, y, r); cv.clipPath(clip, doAntiAlias=True)
    kind = p.get("inside", "blood")
    if kind == "blood":
        cv.drawRect(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), fill(col("#3A0E18")))
        rrect(cv, x - r - 20, y - r * 0.55, x + r + 20, y + r * 0.55, r * 0.5, fill(col("#8E1B2C")))
        rrect(cv, x - r - 20, y - r * 0.42, x + r + 20, y + r * 0.42, r * 0.4, fill(col("#B3263A")))
        for i in range(9):   # red cells drifting along the vessel
            cx = x - r + ((t * 90 + i * 70) % (2 * r + 80)) - 40; cy = y + ((i * 37) % 120 - 60) * r / 230
            oval(cv, cx, cy, 26 * r / 230, 18 * r / 230, fill(col("#E5484D"))); oval(cv, cx, cy, 11 * r / 230, 7 * r / 230, fill(col("#B3263A")))
    elif kind == "milk":   # inside a glass of milk: creamy white with rising bubbles
        cv.drawRect(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), fill(col("#F6F1E7")))
        for i in range(10):
            bx = x - r + (i * 53) % (2 * r); by = y + r - ((t * 60 + i * 41) % (2 * r))
            oval(cv, bx, by, 9 * r / 230, 9 * r / 230, stroke(col("#D9CDB6"), 3))
    elif kind == "bone":
        cv.drawRect(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), fill(col("#0E1A2B")))
        rrect(cv, x - r - 20, y - r * 0.32, x + r + 20, y + r * 0.32, r * 0.2, fill(col("#E9DFC9")))
    else:
        cv.drawRect(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r), fill(col("#0E1A2B")))
    draw_props(cv, p.get("props"), t, W, H)
    sy = y - r + ((t * 0.7) % 1.0) * 2 * r   # scan line
    cv.drawRect(skia.Rect.MakeLTRB(x - r, sy - 3, x + r, sy + 3), fill(skia.ColorSetA(ring, 120), blur=4))
    cv.restore()
    oval(cv, x, y, r, r, stroke(ring, 8)); oval(cv, x, y, r + 14, r + 14, stroke(skia.ColorSetA(ring, 90), 3))
    if p.get("label"):
        f = font(30); w = text_w(p["label"], f) + 34
        rrect(cv, x - w / 2, y + r - 4, x + w / 2, y + r + 42, 12, fill(col("#0E1322")))
        draw_text(cv, p["label"], x, y + r + 30, f, ring)

PROPS.update({"question": _question, "xray": _xray})

from .toon2d_workers import draw_worker as _worker, draw_bone_site as _bone_site  # noqa: E402
PROPS.update({"worker": _worker, "bone_site": _bone_site})


# ------------------------------------------------------------- top word captions (Parent Project style)

def top_captions(cv, lines, t, W, y=300, size=54, max_words=3, backing=False):
    """Shows 1-3 words at a time near the top; the word being spoken is bold white, the rest grey.
    Uses line['caption'] (e.g. Roman Hinglish) if given, spread across the line, else the words list."""
    for ln in lines:
        if not (ln["t0"] - 0.05 <= t <= ln["t1"] + 0.15):
            continue
        if ln.get("no_caption"):   # e.g. the question hook is already on screen in big type
            return
        cap = ln.get("caption")
        if cap:
            ws = cap.split(); n = len(ws); span = (ln["t1"] - ln["t0"]) / max(1, n)
            words = [{"w": w, "t0": ln["t0"] + i * span, "t1": ln["t0"] + (i + 1) * span} for i, w in enumerate(ws)]
        else:
            words = ln.get("words") or []
        if not words: return
        idx = max(0, min(len(words) - 1, next((i for i, w in enumerate(words) if w["t0"] <= t < w["t1"]), len(words) - 1)))
        start = (idx // max_words) * max_words
        chunk = words[start:start + max_words]
        fb, fr = font(size, "Poppins-Bold.ttf"), font(size, "Poppins-SemiBold.ttf")
        sp = size * 0.32
        ws = [(w["w"], fb if start + i == idx else fr) for i, w in enumerate(chunk)]
        total = sum(text_w(w, f) for w, f in ws) + sp * (len(ws) - 1)
        x = W / 2 - total / 2
        if backing:   # light backgrounds (sky): dark plate behind the words
            rrect(cv, x - 26, y - size * 1.15, x + total + 26, y + size * 0.5, 16, fill(col("#0E1322", 190)))
        for i, (w, f) in enumerate(ws):
            on = start + i == idx
            hl = ln.get("highlight") and w.strip(".,!?").lower() in [h.lower() for h in ln["highlight"]]
            ww = text_w(w, f)
            if hl:
                rrect(cv, x - 8, y - size * 0.95, x + ww + 8, y + size * 0.3, 6, fill(col("#2F4FD8")))
                rrect(cv, x - 8, y - size * 0.95, x + ww + 8, y + size * 0.3, 6, stroke(col("#FFFFFF"), 2))
            if on:   # the spoken word pops (quick scale settle) so the eye follows the voice
                kk = clamp((t - (words[idx]["t0"])) / 0.14); z = 1.0 + 0.14 * math.sin(kk * math.pi)
                cv.save(); cv.translate(x + ww / 2, y - size * 0.3); cv.scale(z, z); cv.translate(-(x + ww / 2), -(y - size * 0.3))
                sh = stroke(col("#000000", 110), size * 0.12); sh.setStrokeJoin(skia.Paint.kRound_Join)
                if not hl: cv.drawString(w, x, y, f, sh)
                cv.drawString(w, x, y, f, fill(col("#FFFFFF")))
                cv.restore()
            else:
                cv.drawString(w, x, y, f, fill(col("#FFFFFF") if hl else col("#B9BEC9")))
            x += ww + sp
        return


# ------------------------------------------------------------- sound cues (quality pass)

EVENT_KIND = {"pill": "pop", "icon": "pop", "stat": "pop_big", "big": "stamp", "chapter": "swish", "meter": "riser",
              "grid": "pop", "ruler": "swish", "slider": "swish", "stamp": "stamp", "cta": "ding", "question": "word",
              "xray": "scan", "source": None, "badge": None}


def prop_events(props, dur, _depth=0):
    """[(t, kind, x)] in scene seconds for every prop that enters, so the audio lands on the visual beat."""
    from .toon2d_workers import worker_events, bone_site_events
    ev = []
    for p in props or []:
        k = p.get("type"); t0 = p.get("t0", 0.0); x = p.get("x", 540)
        if k == "worker": ev += worker_events(p, dur)
        elif k == "bone_site": ev += [(t0, "pop", x)] + bone_site_events(p, dur)
        elif k == "question":
            n = sum(len(l.split()) for l in (p.get("lines") or [p.get("text", "")]))
            ev += [(t0 + i * p.get("word_step", 0.12), "word", 540) for i in range(n)]
        elif k == "badge":
            if p.get("unlock_at") is not None: ev.append((p["unlock_at"] + 0.05, "unlock", W_DEFAULT - 120))
        elif k == "meter":
            r0, r1 = p.get("ramp", [t0 + 0.3, t0 + 1.5]); ev += [(t0, "pop", x), (r0, "riser", x)]
        elif EVENT_KIND.get(k):
            ev.append((t0 + (0.0 if k != "stamp" else 0.2), EVENT_KIND[k], x))
        if k == "xray" and _depth < 2:
            ev += prop_events(p.get("props"), dur, _depth + 1)
    # props that share a beat get one cue
    ev.sort(); out = []
    for e in ev:
        if out and e[1] == out[-1][1] and e[0] - out[-1][0] < 0.06: continue
        out.append(e)
    return out


W_DEFAULT = 1080
