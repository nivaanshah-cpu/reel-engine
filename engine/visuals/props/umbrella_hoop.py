"""Props for the basketball and height myth.
{"type": "umbrella_rain", "x": 660, "y": 1400, "open": 0.5, "sun": 3.2, "reopen": 4.0}   umbrellas open in the rain; then the sun is out,
    an umbrella opens again and no rain comes
{"type": "hoop_jump", "x": 660, "y": 1420, "hop": 0.6, "team": 3.4}    two players reach for the hoop; at "team" more tall players join
{"type": "family_height", "x": 690, "y": 1420}                        mummy and papa pass a glowing heart to their child"""
import math
import skia
from ..toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth

NAVY, CORAL, MINT, SKY, YEL, SIL, LIL = "#000078", "#FF6B5B", "#3DDC97", "#4FC3F7", "#FFC93C", "#D5DAE3", "#B38CFF"


def _man(cv, x, y, h, c, arm=None, long_hair=False):
    """Simple rounded figure, feet at y, height h; arm = (dx, dy) hand target from the feet."""
    w = h * .15; r = h * .115
    if long_hair: rrect(cv, x - r * 1.22, y - h * .98, x + r * 1.22, y - h * .66, r, fill(col("#2A1B1B")))
    for d in (-1, 1): lin(cv, x + d * w * .5, y - h * .36, x + d * w * .6, y - 12, stroke(col("#8E9BB8"), h * .075))
    sh = y - h * .70
    if arm:
        lin(cv, x + w * .7, sh + 8, x + arm[0], y + arm[1], stroke(col(c), h * .065)); oval(cv, x + arm[0], y + arm[1], h * .045, h * .045, fill(col("#F0C39A")))
    else: lin(cv, x + w * .8, sh + 8, x + w * 1.25, y - h * .42, stroke(col(c), h * .065))
    lin(cv, x - w * .8, sh + 8, x - w * 1.25, y - h * .42, stroke(col(c), h * .065))
    rrect(cv, x - w, y - h * .76, x + w, y - h * .3, w * .6, fill(col(c)))
    hy = y - h * .76 - r * .9; oval(cv, x, hy, r, r * 1.05, fill(col("#F0C39A")))
    q = skia.Path(); q.addArc(skia.Rect.MakeLTRB(x - r, hy - r * 1.08, x + r, hy + r * .7), 180, 180); q.close(); cv.drawPath(q, fill(col("#2A1B1B")))
    for d in (-1, 1): oval(cv, x + d * r * .36, hy + r * .12, r * .1, r * .14, fill(col("#1B1420")))
    a = skia.Path(); a.addArc(skia.Rect.MakeLTRB(x - r * .4, hy, x + r * .4, hy + r * .65), 20, 140); cv.drawPath(a, stroke(col("#1B1420"), 4))


def _brolly(cv, x, y, s, k, c):
    """Umbrella with handle end at (x, y); k = 0 closed .. 1 open."""
    w = s * (.14 + .86 * k); top = y - s * 1.35
    lin(cv, x, y, x, top - 14, stroke(col(SIL), 9))
    p = skia.Path(); p.moveTo(x - w, top + s * (.85 - .25 * k)); p.cubicTo(x - w, top - s * .1, x - w * .3, top - s * .02, x, top)
    p.cubicTo(x + w * .3, top - s * .02, x + w, top - s * .1, x + w, top + s * (.85 - .25 * k))
    for i in range(4):
        a = x + w - i * w / 2; p.quadTo(a - w / 4, top + s * (.85 - .25 * k) - s * .16 * k, a - w / 2, top + s * (.85 - .25 * k))
    p.close(); cv.drawPath(p, fill(col(c)))
    for d in (-.5, 0, .5): lin(cv, x, top + 6, x + d * w, top + s * (.8 - .25 * k), stroke(col("#FFFFFF", 110), 5))


def _cloud(cv, x, y, s, c, a=255):
    for dx, dy, r in ((-90, 10, 52), (-30, -22, 70), (45, -12, 62), (100, 14, 44)): oval(cv, x + dx * s, y + dy * s, r * s, r * s * .85, fill(col(c, a)))
    rrect(cv, x - 130 * s, y + 4 * s, x + 135 * s, y + 54 * s, 26 * s, fill(col(c, a)))


def _umbrella(cv, p, t, sc, W, H):
    op, sun, re = p.get("open", .5), p.get("sun", 3.2), p.get("reopen", 4.0); s = smooth(clamp((t - sun) / .5))
    cv.save(); cv.translate(p.get("x", 660), p.get("y", 1400)); cv.scale(sc, sc)
    cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-320, -640, 320, 50), 46, 46), True)
    cv.drawRect(skia.Rect.MakeLTRB(-320, -640, 320, 50), fill(col("#26407E")))
    cv.drawRect(skia.Rect.MakeLTRB(-320, -640, 320, 50), fill(col("#7FD3F7", int(255 * s))))
    cv.drawRect(skia.Rect.MakeLTRB(-320, -14, 320, 50), fill(col("#2FA36B")))
    if s > 0:   # sun
        cv.save(); cv.translate(205, -525 + 120 * (1 - s)); cv.rotate(t * 14)
        for i in range(10): cv.rotate(36); lin(cv, 0, -74, 0, -96, stroke(col(YEL, int(255 * s)), 12))
        oval(cv, 0, 0, 58, 58, fill(col(YEL, int(255 * s)))); cv.restore()
    if s < 1:
        al = int(255 * (1 - s))
        for i in range(34):
            x = -310 + (i * 97) % 620; y = -540 + ((t * 760 + i * 173) % 540)
            lin(cv, x, y, x - 7, y + 32, stroke(col("#A9D8FF", int(al * .8)), 5))
        _cloud(cv, -160, -570, 1.15, "#8FA0C4", al); _cloud(cv, 130, -580, 1.2, "#A7B5D2", al)
    for i, (x, h, c, u) in enumerate([(-200, 250, MINT, CORAL), (0, 270, LIL, YEL), (200, 250, CORAL, SKY)]):
        k = smooth(clamp((t - op - i * .18) / .4)) * (1 - smooth(clamp((t - sun - .1) / .3)))
        if i == 1: k = max(k, smooth(clamp((t - re) / .4)))
        show = 1 if i == 1 else 1 - s
        if show <= 0: continue
        q = skia.Paint(); q.setAlphaf(show); cv.saveLayer(None, q)
        _man(cv, x, 6, h, c, arm=(58, -h * .62)); _brolly(cv, x + 58, 6 - h * .70, 120, k, u); cv.restore()
    cv.restore()


def _ball(cv, x, y, r):
    oval(cv, x, y, r, r, fill(col("#F58A3C"))); s = stroke(col("#5A2A10"), 5)
    lin(cv, x - r, y, x + r, y, s); lin(cv, x, y - r, x, y + r, s); oval(cv, x, y, r, r, s)


def _hoop(cv, p, t, sc, W, H):
    hop, team = p.get("hop", .6), p.get("team", 3.4); cv.save(); cv.translate(p.get("x", 660), p.get("y", 1420)); cv.scale(sc, sc)
    oval(cv, 0, 8, 320, 22, fill(col("#000000", 90), blur=10))
    lin(cv, 296, 0, 296, -500, stroke(col(SIL), 22)); rrect(cv, 244, -640, 268, -440, 8, fill(col("#FFFFFF"))); lin(cv, 268, -500, 296, -500, stroke(col(SIL), 16))
    lin(cv, 150, -470, 244, -470, stroke(col(CORAL), 14))
    for i in range(5): lin(cv, 156 + i * 21, -464, 170 + i * 14, -392, stroke(col("#FFFFFF", 190), 4))
    for i in range(1, 3): lin(cv, 158 + i * 4, -464 + i * 24, 238 - i * 6, -464 + i * 24, stroke(col("#FFFFFF", 150), 4))
    j = 62 * abs(math.sin((t - hop) * 2.6)) if t > hop else 0      # everybody jumps the same
    for i, (x, h, c) in enumerate([(-62, 385, SKY), (-238, 395, YEL)]):   # the team: mostly tall players
        k = smooth(clamp((t - team - i * .3) / .35))
        if k > 0:
            q = skia.Paint(); q.setAlphaf(k); cv.saveLayer(None, q); _man(cv, x - 60 * (1 - k), 0, h, c); cv.restore()
    _man(cv, 62, -j, 400, MINT, arm=(70, -462)); _ball(cv, 62 + 74, -j - 500, 36)
    oval(cv, 62, 4, 52, 9, fill(col("#000000", 90)))
    oval(cv, -150, 4, 44, 9, fill(col("#000000", 90))); _man(cv, -150, -j, 290, CORAL, arm=(60, -336))   # the shorter player stays in the team
    cv.restore()


def _heart(cv, x, y, s, c):
    q = skia.Path(); q.moveTo(x, y + s); q.cubicTo(x - s * 1.7, y - s * .2, x - s * .8, y - s * 1.3, x, y - s * .4); q.cubicTo(x + s * .8, y - s * 1.3, x + s * 1.7, y - s * .2, x, y + s); q.close()
    oval(cv, x, y, s * 1.5, s * 1.5, fill(col("#FFFFFF", 90), blur=14)); cv.drawPath(q, fill(col(c)))


def _family(cv, p, t, sc, W, H):
    cv.save(); cv.translate(p.get("x", 690), p.get("y", 1420)); cv.scale(sc, sc); u = t - p.get("t0", 0)
    oval(cv, 0, 8, 290, 22, fill(col("#000000", 90), blur=10))
    _man(cv, -205, 0, 390, LIL, long_hair=True); _man(cv, 205, 0, 420, SKY); _man(cv, 0, 0, 270, YEL)
    for d, c in ((-1, LIL), (1, SKY)):
        for n in range(2):
            k = (u * .8 + n * .5) % 1; x = d * 125 * (1 - k); y = -225 - 110 * math.sin(math.pi * k) - 75 * k
            if u > .2: _heart(cv, x, y - 20, 22, c)
    cv.restore()


PROPS = {"umbrella_rain": _umbrella, "hoop_jump": _hoop, "family_height": _family}
EVENTS = {"umbrella_rain": lambda p: [(p.get("open", .5), "pop", 540), (p.get("sun", 3.2), "swish", 640), (p.get("reopen", 4.0), "pop_big", 640)],
          "hoop_jump": lambda p: [(p.get("hop", .6), "swish", 640), (p.get("team", 3.4), "pop", 640), (p.get("team", 3.4) + .3, "pop", 540)],
          "family_height": lambda p: [(p.get("t0", 0) + .3, "pop_big", 640)]}
