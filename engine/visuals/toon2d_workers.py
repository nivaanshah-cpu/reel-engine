"""Nutrient 'workers' for toon2d explainers (Kids Body Club page): small flat mascots with a role hat, a
symbol on the chest and a tool, that walk, bob, blink and talk. Plus the 'bone_site' prop (a big bone
being built brick by brick, with optional remodelling: old bricks drop out, new ones go in).

Scene props:
  {"type": "worker", "role": "calcium", "x": 300, "y": 1300, "t0": 0.4,
   "walk": [[-120, 300], [0.4, 1.6]],   # optional: from x, to x, over scene seconds
   "action": "hammer|carry|wave|idle|sleep", "talk": [[1.2, 3.0]], "label": "CALCIUM", "scale": 1.0,
   "item": "brick|parcel|lantern|bubble|broom|shield|eye|none", "item_text": "Ca", "mood": "happy|worried|sleepy"}
  {"type": "bone_site", "x": 540, "y": 980, "w": 820, "v0": 0.2, "v1": 0.8, "ramp": [0.5, 3.0], "remodel": true}

Roles (colours, hat, symbol, default tool) live in ROLES; a niche can add or override roles by
passing "body"/"hat"/"symbol" on the prop. All shapes are original vector drawings.
"""
import math
import skia

from .toon2d import col, fill, stroke, oval, rrect, lin, clamp, smooth, cel, squash, ease_out_back

ROLES = {
    "calcium":  {"body": "#F4EFE6", "hat": "hardhat", "hat_color": "#FFC531", "symbol": "Ca", "item": "brick", "label": "CALCIUM", "ink": "#2B2620"},
    "vitamin_d": {"body": "#FFB224", "hat": "cap", "hat_color": "#E5484D", "symbol": "D", "item": "parcel", "label": "VITAMIN D", "ink": "#3A2300"},
    "protein":  {"body": "#C8643B", "hat": "hardhat", "hat_color": "#FFC531", "symbol": "P", "item": "brick", "label": "PROTEIN", "pattern": "brick", "ink": "#FFFFFF"},
    "iron":     {"body": "#D93F4C", "hat": "cap", "hat_color": "#1E2A44", "symbol": "Fe", "item": "bubble", "label": "IRON", "ink": "#FFFFFF"},
    "vitamin_c": {"body": "#FF8A3D", "hat": "none", "symbol": "C", "item": "none", "label": "VITAMIN C", "ink": "#FFFFFF"},
    "zinc":     {"body": "#8E9BB0", "hat": "helmet", "hat_color": "#3E7BFA", "symbol": "Zn", "item": "shield", "label": "ZINC", "ink": "#FFFFFF"},
    "vitamin_a": {"body": "#F28C28", "hat": "none", "symbol": "A", "item": "eye", "label": "VITAMIN A", "ink": "#FFFFFF"},
    "b12":      {"body": "#B05CE0", "hat": "cap", "hat_color": "#FFFFFF", "symbol": "B12", "item": "none", "label": "B12", "ink": "#FFFFFF"},
    "fibre":    {"body": "#4FAF5A", "hat": "none", "symbol": "F", "item": "broom", "label": "FIBRE", "ink": "#FFFFFF"},
    "night":    {"body": "#3B4A8C", "hat": "helmet_lamp", "hat_color": "#232C55", "symbol": "Zz", "item": "lantern", "label": "NIGHT SHIFT", "ink": "#E9F7A8"},
    "water":    {"body": "#58B7F0", "hat": "none", "symbol": "H2O", "item": "none", "label": "PAANI", "ink": "#FFFFFF"},
}

BW, BH = 150, 175     # body size at scale 1 (feet at y=0, body above)


def _font(size, bold=True):
    from .toon2d_props import font
    return font(size, "Poppins-Black.ttf" if bold else "Poppins-ExtraBold.ttf")


def _txt(cv, s, x, y, f, c):
    w = f.measureText(s); cv.drawString(s, x - w / 2, y, f, fill(c)); return w


def _item(cv, kind, text, t, c_body):
    """Tool held at the right hand; drawn around (0,0)."""
    if kind == "brick":
        rrect(cv, -34, -22, 34, 22, 5, fill(col("#E9DFC9"))); rrect(cv, -34, -22, 34, 22, 5, stroke(col("#B7A887"), 4))
        lin(cv, -34, 0, 34, 0, stroke(col("#CDBF9F"), 3)); lin(cv, 0, -22, 0, 0, stroke(col("#CDBF9F"), 3))
    elif kind == "parcel":
        rrect(cv, -40, -34, 40, 30, 6, fill(col("#C98A4B"))); lin(cv, -40, -4, 40, -4, stroke(col("#8E5A2B"), 6))
        lin(cv, 0, -34, 0, 30, stroke(col("#8E5A2B"), 6))
        if text:
            rrect(cv, -26, 4, 26, 28, 5, fill(col("#FFFFFF"))); _txt(cv, text, 0, 24, _font(22), col("#2B2620"))
    elif kind == "lantern":
        glow = 0.7 + 0.3 * math.sin(t * 5)
        oval(cv, 0, 0, 70, 70, fill(col("#FFE9A8", int(70 * glow)), blur=24))
        rrect(cv, -18, -26, 18, 26, 6, fill(col("#FFF1C2"))); rrect(cv, -18, -26, 18, 26, 6, stroke(col("#232C55"), 4))
        lin(cv, -12, -36, 12, -36, stroke(col("#232C55"), 5))
    elif kind == "bubble":
        bob = 4 * math.sin(t * 3)
        oval(cv, 0, bob, 34, 34, fill(col("#8FD3FF", 200))); oval(cv, -10, bob - 12, 8, 8, fill(col("#FFFFFF", 200)))
        _txt(cv, "O2", 0, bob + 10, _font(24), col("#0B3A66"))
    elif kind == "broom":
        lin(cv, -10, -60, 10, 30, stroke(col("#8E5A2B"), 7))
        p = skia.Path(); p.moveTo(-10, 26); p.lineTo(34, 26); p.lineTo(40, 60); p.lineTo(-22, 60); p.close(); cv.drawPath(p, fill(col("#E8C35B")))
    elif kind == "shield":
        p = skia.Path(); p.moveTo(0, -36); p.lineTo(32, -24); p.quadTo(30, 20, 0, 38); p.quadTo(-30, 20, -32, -24); p.close()
        cv.drawPath(p, fill(col("#3E7BFA"))); cv.drawPath(p, stroke(col("#FFFFFF"), 4))
    elif kind == "eye":
        p = skia.Path(); p.moveTo(-34, 0); p.quadTo(0, -30, 34, 0); p.quadTo(0, 30, -34, 0); p.close()
        cv.drawPath(p, fill(col("#FFFFFF"))); oval(cv, 0, 0, 12, 12, fill(col("#1E2A44")))


def _hat(cv, kind, c, t, rim="warm"):
    hexc = "#%02X%02X%02X" % (skia.ColorGetR(c), skia.ColorGetG(c), skia.ColorGetB(c))
    if kind == "hardhat":
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-62, -BH - 46, 62, -BH + 50), 180, 180); p.close()
        cel(cv, p, hexc, rim, shadow=0.8)
        brim = skia.Path(); brim.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-80, -BH + 2, 80, -BH + 16), 7, 7))
        cel(cv, brim, hexc, rim, shadow=0.7, spec=False)
        rrect(cv, -8, -BH - 46, 8, -BH + 2, 4, fill(col("#000000", 34)))
        rrect(cv, -38, -BH - 30, -26, -BH - 6, 6, fill(col("#FFFFFF", 90)))      # glossy streak
    elif kind == "cap":
        bill = skia.Path(); bill.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(10, -BH - 2, 96, -BH + 12), 7, 7))
        cel(cv, bill, hexc, rim, shadow=0.68, spec=False)
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-58, -BH - 36, 58, -BH + 44), 180, 180); p.close()
        cel(cv, p, hexc, rim, shadow=0.8)
        oval(cv, 0, -BH - 34, 7, 5, fill(col(hexc, k=0.7)))
    elif kind in ("helmet", "helmet_lamp"):
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-66, -BH - 40, 66, -BH + 64), 180, 180); p.close()
        cel(cv, p, hexc, rim, shadow=0.8)
        if kind == "helmet_lamp":
            g = 0.75 + 0.25 * math.sin(t * 4)
            oval(cv, 0, -BH - 6, 46, 46, fill(col("#FFF4B8", int(90 * g)), blur=14))
            oval(cv, 0, -BH - 6, 15, 15, fill(col("#FFF4B8")))


def _hits(p, t, dur=None):
    """Hammer impact times (scene seconds) up to t: the hammer is lowest when sin(7t) = 1."""
    t0 = p.get("t0", 0.0); out = []; k = 0
    while True:
        h = (math.pi / 2 + 2 * math.pi * k) / 7; k += 1
        if h > (dur if dur is not None else t): return out
        if h >= t0 + 0.2: out.append(h)


def _rim_for(p):
    return p.get("rim", "warm")


def draw_worker(cv, p, t, sc, W, H):
    role = dict(ROLES.get(p.get("role", "calcium"), ROLES["calcium"]))
    role.update({k: p[k] for k in ("body", "hat", "hat_color", "symbol", "item", "label", "ink", "pattern") if k in p})
    x, y = p.get("x", W / 2), p.get("y", 1300); s = p.get("scale", 1.0)
    walking, facing = False, p.get("facing", 1)
    t0 = p.get("t0", 0.0); rim = _rim_for(p)
    lean = 0.0; sx_, sy_ = 1.0, 1.0; yoff = 0.0
    walk_k = None
    if p.get("walk"):
        (xa, xb), (ta, tb) = p["walk"]; k = clamp((t - ta) / max(0.01, tb - ta)); walk_k = k
        x = xa + (xb - xa) * smooth(k); walking = 0 < k < 1
        facing = 1 if xb >= xa else -1
        if k >= 1: facing = p.get("facing", facing)
        if walking:
            lean = 7 * facing * math.sin(math.pi * min(1, k * 3)) ** 0.5
        if ta - 0.22 <= t < ta:            # anticipation: crouch and lean back before setting off
            a = (t - (ta - 0.22)) / 0.22; sy_ *= 1 - 0.08 * math.sin(a * math.pi); lean = -4 * facing * math.sin(a * math.pi)
        if t >= tb:                        # arrive: overshoot lean that settles
            d = t - tb; lean = 8 * facing * math.exp(-d * 5) * math.sin(d * 13 + 0.4)
            ax, ay = squash(t, tb, 0.10, 18, 6); sx_ *= ax; sy_ *= ay
    action = p.get("action", "idle"); mood = p.get("mood", "happy")
    talking = any(a <= t <= b for a, b in p.get("talk", []))
    ph = t * 9 + p.get("phase", 0)
    # entrance: drop in and land with a squash (pop handles alpha/scale)
    d_in = t - t0
    if not p.get("walk") and 0 <= d_in < 0.2:
        yoff = -90 * (1 - d_in / 0.2) ** 2; sx_, sy_ = 0.9, 1.12
    elif not p.get("walk"):
        ax, ay = squash(t, t0 + 0.2, 0.2); sx_ *= ax; sy_ *= ay
    if walking:   # step contacts
        c = abs(math.cos(ph)); sy_ *= 1 - 0.05 * c ** 4; sx_ *= 1 + 0.04 * c ** 4
    breath = 1 + 0.018 * math.sin(t * 2.4 + p.get("phase", 0))
    sy_ *= breath; sx_ *= 2 - breath
    if action == "hammer":
        hs = _hits(p, t)
        if hs: ax, ay = squash(t, hs[-1], 0.07, 26, 10); sx_ *= ax; sy_ *= ay
    if talking:
        sy_ *= 1 + 0.025 * abs(math.sin(t * 14))
    bob = abs(math.sin(ph)) * 10 if walking else 3 * math.sin(t * 2.4 + p.get("phase", 0))
    body_hex = role["body"]; body = col(body_hex); dark = col(body_hex, k=0.72)
    cv.save(); cv.translate(x, y + yoff * sc * s); cv.scale(sc * s, sc * s)
    sh_k = 1 - min(0.5, -yoff / 180)
    oval(cv, 0, 4, 78 * sx_ * sh_k, 14 * sh_k, fill(col("#000000", 80), blur=6))
    oval(cv, 0, 2, 50 * sx_, 7, fill(col("#000000", 70), blur=3))       # contact shadow
    cv.rotate(lean); cv.scale(sx_, sy_)
    # legs
    sw = math.sin(ph) * 16 if walking else 0
    for i, lx0 in enumerate((-30, 30)):
        d = sw if i == 0 else -sw
        lin(cv, lx0, -40, lx0 + d, -4, stroke(col("#1E2A44"), 20))
        oval(cv, lx0 + d + 6 * facing, -2, 18, 9, fill(col("#1E2A44"))); oval(cv, lx0 + d + 2 * facing, -6, 8, 3, fill(col("#FFFFFF", 50)))
    cv.translate(0, -bob)
    # body (capsule) with cel shading, rim and gloss
    r = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-BW / 2, -BH - 20, BW / 2, -26), 66, 66)
    bp = skia.Path(); bp.addRRect(r)
    cel(cv, bp, body_hex, rim, shadow=0.76)
    if role.get("pattern") == "brick":
        cv.save(); cv.clipRRect(r, True)
        for j, yy in enumerate(range(-BH, -40, 30)):
            lin(cv, -BW / 2, yy, BW / 2, yy, stroke(col(body_hex, 150, 0.7), 4))
            for xx in range(-BW // 2 + (j % 2) * 30, BW // 2, 60):
                lin(cv, xx, yy, xx, yy + 30, stroke(col(body_hex, 150, 0.7), 4))
        cv.restore()
    # belt / overall band for a "uniform" read
    cv.save(); cv.clipRRect(r, True)
    cv.drawRect(skia.Rect.MakeLTRB(-BW / 2, -52, BW / 2, -40), fill(col("#000000", 40)))
    cv.restore()
    # face: eyes with lids, big catchlights, pupils that glance
    bl = (t * 1.3 + p.get("phase", 0)) % 3.6
    lid = 1.0 if mood == "sleepy" else (math.sin(bl / 0.16 * math.pi) if bl < 0.16 else 0.0)
    ey = -BH + 52
    glance = 0.0 if walking else 3 * math.sin(t * 0.8 + p.get("phase", 0)) ** 9
    for ex in (-26, 26):
        exx = ex + 6 * facing
        oval(cv, exx, ey, 16, 19, fill(col("#FFFFFF")))
        oval(cv, exx, ey - 6, 16, 12, fill(col("#C9D3E6", 60)))         # lid shade on the eyeball
        px = exx + (4 * facing) + glance
        oval(cv, px, ey + 3, 9, 10.5, fill(col("#1B1B22")))
        oval(cv, px, ey + 3, 5, 6, fill(col("#3A3550")))
        oval(cv, px + 3.5, ey - 1.5, 4.2, 4.2, fill(col("#FFFFFF")))       # catchlight
        oval(cv, px - 3, ey + 7, 1.8, 1.8, fill(col("#FFFFFF", 200)))
        if lid > 0.02:   # upper lid comes down in body colour
            top = ey - 20; cv.drawRect(skia.Rect.MakeLTRB(exx - 18, top, exx + 18, top + 40 * lid), fill(col(body_hex, k=0.95)))
            lin(cv, exx - 15, top + 40 * lid, exx + 15, top + 40 * lid, stroke(col("#1E1E1E"), 4))
    if mood == "worried":
        for ex, a in ((-26, 1), (26, -1)):
            lin(cv, ex - 14, ey - 30 + 6 * a, ex + 14, ey - 30 - 6 * a, stroke(col("#1E1E1E"), 5))
    else:
        for ex in (-26, 26):
            pth = skia.Path(); pth.moveTo(ex - 12 + 6 * facing, ey - 27); pth.quadTo(ex + 6 * facing, ey - 34 - 3 * talking, ex + 12 + 6 * facing, ey - 27)
            cv.drawPath(pth, stroke(col(body_hex, k=0.45), 5))
    oval(cv, -48, ey + 26, 13, 8, fill(col("#FF6F7A", 120), blur=2)); oval(cv, 48, ey + 26, 13, 8, fill(col("#FF6F7A", 120), blur=2))
    my = ey + 34
    if talking:
        o = 6 + 10 * abs(math.sin(t * 14))
        oval(cv, 6 * facing, my + 2, 14, o, fill(col("#5A1A1A")))
        oval(cv, 6 * facing, my + 2 + o * 0.45, 8, o * 0.35, fill(col("#E86A6A")))   # tongue
    elif mood == "worried":
        pth = skia.Path(); pth.moveTo(-14 + 6 * facing, my + 6); pth.quadTo(6 * facing, my - 6, 14 + 6 * facing, my + 6); cv.drawPath(pth, stroke(col("#1E1E1E"), 5))
    else:
        pth = skia.Path(); pth.moveTo(-16 + 6 * facing, my - 3); pth.quadTo(6 * facing, my + 16, 16 + 6 * facing, my - 3); pth.close()
        cv.drawPath(pth, fill(col("#5A1A1A"))); cv.drawPath(pth, stroke(col("#1E1E1E"), 3))
    # chest badge
    sym = role.get("symbol", "")
    if sym:
        fs = 44 if len(sym) <= 2 else 32
        oval(cv, 2, -70, 36, 28, fill(col("#000000", 40), blur=3))
        oval(cv, 0, -72, 36, 28, fill(col("#FFFFFF", 90)))
        oval(cv, -10, -84, 14, 6, fill(col("#FFFFFF", 110)))
        _txt(cv, sym, 0, -72 + fs * 0.36, _font(fs), col(role.get("ink", "#FFFFFF")))
    # arms (with overlap: they trail the body by a beat) + tool
    swing = math.sin(ph - 0.7) * 10 if walking else 0
    drag = -lean * 1.6
    lx, ly = -BW / 2 + 6, -96
    arm = stroke(col(body_hex, k=0.92), 18)
    if action == "wave":
        a = math.sin(t * 8 - 0.5) * 14
        lin(cv, lx, ly, lx - 40, ly - 70 + a, arm); oval(cv, lx - 40, ly - 70 + a, 13, 13, fill(dark))
    else:
        lin(cv, lx, ly, lx - 22 + drag, ly + 52 + swing, arm); oval(cv, lx - 22 + drag, ly + 52 + swing, 13, 13, fill(dark))
    rx, ry = BW / 2 - 6, -96
    item = role.get("item", "none") if p.get("item") != "none" else "none"
    if action == "hammer":
        a = (math.sin(t * 7) + 1) / 2; a = a ** 2.2          # slow wind-up, fast strike
        hx, hy = rx + 44, ry - 30 + 40 * a
        lin(cv, rx, ry, hx, hy, arm); oval(cv, hx, hy, 13, 13, fill(dark))
        cv.save(); cv.translate(hx, hy); cv.rotate(-30 + 60 * a)
        lin(cv, 0, 0, 0, -56, stroke(col("#8E5A2B"), 8)); rrect(cv, -24, -72, 24, -52, 5, fill(col("#9AA3B2")))
        rrect(cv, -24, -72, 24, -66, 3, fill(col("#FFFFFF", 90))); cv.restore()
    elif action == "carry" or (item != "none" and action not in ("sleep",)):
        lag = math.sin(ph - 1.2) * 4 if walking else 1.5 * math.sin(t * 2.4 - 0.8)
        hx, hy = rx + 28 + drag, ry + 10 - swing * 0.4
        lin(cv, rx, ry, hx, hy, arm)
        cv.save(); cv.translate(hx + 30, hy - 10 + lag); cv.rotate(lean * 0.8 + lag)
        _item(cv, item, p.get("item_text", role.get("item_text", "")), t, body); cv.restore()
        oval(cv, hx, hy, 13, 13, fill(dark))
    else:
        lin(cv, rx, ry, rx + 22 + drag, ry + 52 - swing, arm); oval(cv, rx + 22 + drag, ry + 52 - swing, 13, 13, fill(dark))
    # hat trails the head slightly (secondary motion)
    hat_lag = (math.sin(ph - 1.0) * 3 if walking else 0) + (1 - sy_) * 40
    cv.save(); cv.translate(0, hat_lag)
    _hat(cv, role.get("hat", "none"), col(role.get("hat_color", "#FFC531")), t, rim)
    cv.restore()
    cv.restore()
    # name tag (not mirrored, not bobbing); slides up a beat after the worker lands
    lab = p.get("label", role.get("label"))
    if lab:
        k = ease_out_back(clamp((t - t0 - 0.25) / 0.35)) if not p.get("walk") else 1.0
        if k > 0.01:
            f = _font(30, bold=False); w = f.measureText(lab) + 34
            tx, ty = x, y + 34 * sc * s + 26 + 20 * (1 - k)
            cv.save(); cv.translate(tx, ty); cv.scale(sc * max(0.01, k), sc * max(0.01, k))
            rrect(cv, -w / 2, -20, w / 2, 28, 12, fill(col("#000000", 70), blur=4))
            rrect(cv, -w / 2, -24, w / 2, 24, 12, fill(col("#0E1322", 235))); rrect(cv, -w / 2, -24, w / 2, 24, 12, stroke(body, 3))
            _txt(cv, lab, 0, 11, f, col("#FFFFFF")); cv.restore()


def worker_events(p, dur):
    """Sound cues for one worker prop, in scene seconds: [(t, kind, x)]."""
    x = p.get("x", 540); ev = []
    t0 = p.get("t0", 0.0)
    if p.get("walk"):
        (xa, xb), (ta, tb) = p["walk"]
        ev.append((max(0.0, ta - 0.05), "whoosh_s", (xa + xb) / 2))
        k = 0; ph0 = p.get("phase", 0)
        while True:   # footsteps at each contact (|cos(ph)| = 1, ph = 9t + phase)
            ts = (k * math.pi - ph0) / 9; k += 1
            if ts > tb: break
            if ts >= ta + 0.05:
                fx = xa + (xb - xa) * smooth((ts - ta) / max(0.01, tb - ta)); ev.append((ts, "step", fx))
        ev.append((tb, "land", xb))
    else:
        ev.append((t0 + 0.2, "land", x))
    if p.get("action") == "hammer":
        ev += [(h, "clank", x) for h in _hits(p, dur, dur)]
    return [e for e in ev if 0 <= e[0] < dur]


def bone_site_events(p, dur):
    r0, r1 = p.get("ramp", [p.get("t0", 0) + 0.3, p.get("t0", 0) + 2.5])
    n = 9; return [(r0 + (r1 - r0) * i / n, "brick", p.get("x", 540) - 300 + 600 * i / n) for i in range(n)]


# ------------------------------------------------------------- bone construction site

def _bone_path(w, h):
    """Horizontal bone outline centred at (0,0), width w, shaft height h."""
    r = h * 0.85; L = w / 2 - r * 0.9
    p = skia.Path()
    shaft = skia.Path(); shaft.addRect(skia.Rect.MakeLTRB(-L, -h / 2, L, h / 2))
    knobs = skia.Path()
    for sx in (-1, 1):
        for sy in (-1, 1):
            knobs.addCircle(sx * L, sy * h * 0.45, r * 0.62)
    return skia.Op(shaft, knobs, skia.PathOp.kUnion_PathOp)


def draw_bone_site(cv, p, t, sc, W, H):
    x, y, w = p.get("x", W / 2), p.get("y", 980), p.get("w", 820); h = p.get("h", w * 0.26)
    r0, r1 = p.get("ramp", [p.get("t0", 0) + 0.3, p.get("t0", 0) + 2.5])
    v = p.get("v0", 0.2) + (p.get("v1", 0.8) - p.get("v0", 0.2)) * smooth((t - r0) / max(0.01, r1 - r0))
    path = _bone_path(w, h)
    cv.save(); cv.translate(x, y); cv.scale(sc, sc)
    cv.drawPath(path, fill(col("#FFF4DC", 40), blur=30))
    cv.drawPath(path, fill(col("#141A2B")))
    b = path.getBounds(); bw, bh = 44, 26
    cv.save(); cv.clipPath(path, doAntiAlias=True)
    cols = int(b.width() / bw) + 2; rows = int(b.height() / bh) + 2
    n = cols * rows
    for i in range(n):
        rr, cc = divmod(i, cols)
        bx = b.left() + cc * bw + (bw / 2 if rr % 2 else 0) - bw / 2; by = b.bottom() - (rr + 1) * bh
        order = (rr * cols + cc) / n   # bottom-up build
        on = order < v
        if p.get("remodel") and on:   # a few bricks drop out and come back, out of phase
            ph = (t * 0.9 + (i * 0.37) % 1.0) % 2.2
            if (i * 7) % 11 == 0 and ph < 0.55: on = False
        rrect(cv, bx + 4, by + 4, bx + bw - 4, by + bh - 4, 4, stroke(col("#3A4462"), 2))
        if on:   # newest bricks drop into place with a little bounce
            a = clamp((v - order) * n / 5.0) if not p.get("remodel") else 1.0
            dy = -38 * (1 - ease_out_back(a, 2.4)) if a < 1 else 0.0
            if a > 0.02:
                rrect(cv, bx + 2, by + 2 + dy, bx + bw - 2, by + bh - 2 + dy, 4, fill(col("#F1E6CF", int(255 * min(1, a * 3)))))
                lin(cv, bx + 5, by + 5 + dy, bx + bw - 8, by + 5 + dy, stroke(col("#FFFFFF", 150), 3))
                lin(cv, bx + 4, by + bh - 4 + dy, bx + bw - 4, by + bh - 4 + dy, stroke(col("#CDB98F"), 3))
    cv.restore()
    gl = stroke(col("#FFE9B0", int(70 + 40 * math.sin(t * 3))), 14); gl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8))
    cv.drawPath(path, gl)
    cv.drawPath(path, stroke(col("#F6EBD3"), 7))
    # scaffold
    sc_c = stroke(col("#FFC531", 200), 6)
    for xx in (-w * 0.28, 0, w * 0.28):
        lin(cv, xx, -h * 1.15, xx, h * 0.85, sc_c)
    lin(cv, -w * 0.34, -h * 1.15, w * 0.34, -h * 1.15, sc_c)
    if p.get("label"):
        from .toon2d_props import font
        f = font(32); lw = f.measureText(p["label"]) + 36
        rrect(cv, -lw / 2, -h * 1.15 - 70, lw / 2, -h * 1.15 - 24, 10, fill(col("#0E1322")))
        _txt(cv, p["label"], 0, -h * 1.15 - 36, f, col("#FFC531"))
    cv.restore()
