"""toon2d: flat 2D cartoon scene renderer, drawn entirely in code (skia-python). Free, no AI credits.

Contract (shared with the story template):
    render(scene, lines, duration, out_path, assets_dir, size=(1080, 1920)) -> out_path  (silent mp4)

scene = {
  "id": "s1",
  "bg": "living_room_evening",          # see BACKGROUNDS; or assets_dir/bg/<name>.png
  "camera": "static" | "push_in" | "pan" | "close_<who>",
  "characters": [{"who": "pari", "pose": "talking", "pos": "left"|"right"|"center"|<x px>,
                  "expr": optional, "look": "<who>"|"camera" (optional),
                  "hop": [period_s, height_px] (optional, hops on the spot)}],
}
lines = [{"speaker": "pari", "t0": 0.2, "t1": 2.1, "text": "...", "words": [{"w","t0","t1"}] (optional),
          "pose": optional pose for the speaker during this line, "expr": optional}]
Times are relative to the scene start.

Characters are described by assets_dir/characters/<who>.yaml (colours, build, hair, outfit), so a new
page gets new characters with no code changes. See DEFAULT_CAST for the fields.

Poses: idle talking happy surprised thinking pointing waving arms_crossed shrug facepalm hands_on_hips
Expressions: neutral happy laugh surprised thinking annoyed sad smug worried
"""
import math, subprocess, sys
from pathlib import Path
import numpy as np
import skia

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

FPS = 30

# ------------------------------------------------------------------ colours / helpers

def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def col(h, a=255, k=1.0):
    r, g, b = _rgb(h) if isinstance(h, str) else h
    r, g, b = (max(0, min(255, int(c * k))) for c in (r, g, b))
    return skia.ColorSetARGB(int(a), r, g, b)


def fill(c, blur=0):
    p = skia.Paint(AntiAlias=True, Color=c)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def stroke(c, w, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(AntiAlias=True, Color=c, Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    p.setStrokeCap(cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def oval(cv, cx, cy, rx, ry, p):
    cv.drawOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry), p)


def rrect(cv, x0, y0, x1, y1, r, p):
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, y0, x1, y1), r, r), p)


def lin(cv, x0, y0, x1, y1, p):
    cv.drawLine(x0, y0, x1, y1, p)


def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)


def vgrad(y0, y1, c0, c1):
    return skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [c0, c1])


def rgrad(cx, cy, r, c0, c1):
    return skia.GradientShader.MakeRadial(skia.Point(cx, cy), r, [c0, c1])


# ------------------------------------------------------------------ lighting (quality pass)
# Key light from the top-left, a warm/cool rim from the back-right. Everything stays flat-graphic
# (no outlines, Parent Project look) but gets a cel shadow, a soft top light and a rim, which is what
# makes flat characters read as "finished" instead of "clip-art".

RIM = {"warm": "#FFE3B3", "cool": "#A9D4FF", "day": "#FFFFFF"}


def cel(cv, path, base, rim="warm", shadow=0.74, rim_w=None, spec=True, cool_shadow="#2A2350"):
    """Paint `path` (already drawn flat or not) with: top-lit gradient, a cel-shadow crescent on the
    lower-right, a rim light on the right edge and a specular dot top-left. base = hex colour."""
    b = path.getBounds(); w, h = b.width(), b.height()
    g = fill(col("#000000")); g.setShader(vgrad(b.top(), b.bottom(), col(base, k=1.07), col(base, k=0.9)))
    cv.drawPath(path, g)
    cv.save(); cv.clipPath(path, doAntiAlias=True)
    # cel shadow: the shape minus itself shifted up-left
    off = skia.Path(path); off.offset(-0.16 * w, -0.12 * h)
    cres = skia.Op(path, off, skia.PathOp.kDifference_PathOp)
    if cres is not None:
        sp = fill(col(base, 255, shadow)); cv.drawPath(cres, sp)
        cv.drawPath(cres, fill(col(cool_shadow, 40)))
    # rim light: thin crescent on the right/top-right edge
    rw = rim_w or max(3.0, 0.045 * w)
    off2 = skia.Path(path); off2.offset(-rw, rw * 0.35)
    rimp = skia.Op(path, off2, skia.PathOp.kDifference_PathOp)
    if rimp is not None and rim:
        cv.drawPath(rimp, fill(col(RIM.get(rim, rim), 190)))
    # soft top-left key light
    if spec:
        oval(cv, b.left() + 0.3 * w, b.top() + 0.22 * h, 0.2 * w, 0.12 * h, fill(col("#FFFFFF", 70), blur=max(2, 0.05 * w)))
        oval(cv, b.left() + 0.26 * w, b.top() + 0.17 * h, 0.05 * w, 0.03 * h, fill(col("#FFFFFF", 170)))
    cv.restore()


def squash(t, t0, amt=0.22, freq=22.0, damp=7.0):
    """Damped squash/stretch after an impact at t0: returns (sx, sy) about the feet (volume kept)."""
    d = t - t0
    if d < 0 or d > 1.2: return 1.0, 1.0
    sy = 1 - amt * math.exp(-d * damp) * math.cos(d * freq)
    return 1 / math.sqrt(sy), sy


def ease_out_back(k, s=1.70158):
    k = clamp(k) - 1; return 1 + (s + 1) * k ** 3 + s * k ** 2


def ease_out_cubic(k): k = clamp(k); return 1 - (1 - k) ** 3


# ------------------------------------------------------------------ cast

DEFAULT_CAST = {
    "pari": {"name": "Pari", "build": "kid", "gender": "f", "skin": "#C98B5F",
             "hair": {"style": "braids", "color": "#1C1412", "ribbon": "#E0303F"},
             "top": {"style": "kurta", "color": "#F0A81C", "pattern": "dots", "pattern_color": "#FFF4D6"},
             "bottom": {"color": "#263266"}, "shoes": "#E0303F", "blush": True},
    "papa": {"name": "Papa", "build": "adult", "gender": "m", "skin": "#B57A4E",
             "hair": {"style": "short", "color": "#17110F"},
             "glasses": "#1E1E1E", "mustache": True, "stubble": True,
             "top": {"style": "tshirt", "color": "#5E7FA3"},
             "bottom": {"color": "#3A3E46"}, "shoes": "#2A2A2A"},
    "mummy": {"name": "Mummy", "build": "adult", "gender": "f", "skin": "#C08458",
              "hair": {"style": "bun", "color": "#1A1311"}, "bindi": "#C81E3A",
              "top": {"style": "kurta", "color": "#1F8A7A", "pattern": "stripes", "pattern_color": "#7FD3C3"},
              "bottom": {"color": "#F2E6D0"}, "shoes": "#8A4B2A", "earrings": "#E8B730"},
    "chhotu": {"name": "Chhotu", "build": "kid", "gender": "m", "skin": "#C98B5F",
               "hair": {"style": "short", "color": "#1C1412"},
               "top": {"style": "tshirt", "color": "#E2523B", "pattern": "stripe_band", "pattern_color": "#FFFFFF"},
               "bottom": {"color": "#2D4E8A"}, "shoes": "#FFFFFF", "blush": True},
}


def load_cast(assets_dir):
    cast = {k: dict(v) for k, v in DEFAULT_CAST.items()}
    d = Path(assets_dir or ".") / "characters"
    if yaml and d.exists():
        for p in d.glob("*.yaml"):
            cast[p.stem] = yaml.safe_load(open(p, encoding="utf-8"))
    return cast


# ------------------------------------------------------------------ expressions & poses

# brow_raise, brow_angle(+ inner down), lid_up, lid_low, smile(-1..1), mouth_w, open_base, mouth_kind
EXPR = {
    "neutral":   (0.05, 0.0, 0.08, 0.0, 0.30, 1.00, 0.0, "line"),
    "happy":     (0.30, -0.1, 0.10, 0.22, 0.95, 1.15, 0.0, "line"),
    "laugh":     (0.45, -0.1, 0.35, 0.35, 0.90, 1.25, 0.65, "open"),
    "surprised": (0.95, -0.25, 0.0, 0.0, 0.0, 0.70, 0.55, "o"),
    "thinking":  (0.55, 0.0, 0.18, 0.0, -0.10, 0.75, 0.0, "side"),
    "annoyed":   (-0.15, 0.65, 0.42, 0.05, -0.35, 0.85, 0.0, "line"),
    "sad":       (0.25, -0.70, 0.28, 0.0, -0.60, 0.80, 0.0, "line"),
    "smug":      (0.15, 0.20, 0.45, 0.15, 0.65, 1.00, 0.0, "smirk"),
    "worried":   (0.55, -0.55, 0.05, 0.0, -0.30, 0.80, 0.08, "line"),
    "sleepy":    (0.0, 0.0, 0.78, 0.1, 0.20, 0.80, 0.0, "line"),
}
POSE_EXPR = {"idle": "neutral", "talking": "neutral", "happy": "happy", "surprised": "surprised",
             "thinking": "thinking", "pointing": "happy", "waving": "happy", "arms_crossed": "smug",
             "shrug": "worried", "facepalm": "annoyed", "hands_on_hips": "smug"}


class Rig:
    """Skeleton numbers for a build, in units of u (head half-width)."""

    def __init__(self, spec):
        kid = spec.get("build") == "kid"; f = spec.get("gender") == "f"
        self.kid = kid
        self.u = 104 if kid else 108
        self.leg = 2.35 if kid else 3.5
        self.torso = 2.05 if kid else 2.85
        self.neck = 0.18 if kid else 0.32
        self.sw = 0.88 if kid else (1.02 if f else 1.18)
        self.hip = 0.74 if kid else (0.95 if f else 0.9)
        self.ua = 0.98 if kid else 1.28
        self.fa = 0.92 if kid else 1.18
        self.arm_w = 0.36 if kid else 0.40
        self.eye_rx = 0.27 if kid else 0.22
        self.eye_ry = 0.31 if kid else 0.25


# ------------------------------------------------------------------ character drawing

class Character:
    def __init__(self, who, spec, x, floor, scale=1.0, facing=0.0):
        self.who, self.s, self.rig = who, spec, Rig(spec)
        self.x, self.floor, self.scale, self.facing = x, floor, scale, facing
        self.hands = None      # smoothed hand targets
        self.expr_v = None     # smoothed expression vector
        self.mouth = 0.0
        self.snap = False
        self.outline = True
        self.lit = False          # quality pass: cel shadow + rim light on face/torso
        self.rim = "warm"
        self.enter = None         # scene time the character drops in (squash on landing)
        self.hop = None           # [period_s, height_px]: keeps hopping on the spot (e.g. with a jump_rope prop)
        self.phase = (hash(who) % 100) / 17.0
        self.rng = np.random.default_rng(abs(hash(who)) % 2 ** 32)
        self.blinks = self._blink_times(120)

    def _blink_times(self, dur):
        t, out = 0.6 + self.rng.uniform(0, 1.5), []
        while t < dur:
            out.append(t); t += self.rng.uniform(2.0, 4.2)
        return out

    def blink(self, t):
        for b in self.blinks:
            d = t - b
            if 0 <= d < 0.16:
                return math.sin(d / 0.16 * math.pi)
        return 0.0

    # ---- geometry
    def skel(self, shrug=0.0, breath=0.0):
        r, u = self.rig, self.rig.u
        hip_y = -r.leg * u
        sh_y = hip_y - r.torso * u * (1 + 0.012 * breath) - shrug * 0.16 * u
        head_cy = sh_y - r.neck * u - 1.12 * u
        return dict(hip_y=hip_y, sh_y=sh_y, head_cy=head_cy)

    def hand_targets(self, pose, sk, t, speaking, other_dir):
        r, u = self.rig, self.rig.u
        L = (r.ua + r.fa) * u
        sx = (r.sw - 0.14) * u; sy = sk["sh_y"] + 0.22 * u
        hc = sk["head_cy"]
        g = 1 if other_dir >= 0 else -1      # side facing the other character
        wob = math.sin(t * 5.3 + self.phase); wob2 = math.sin(t * 3.1 + self.phase * 2)

        def rel(side, dx, dy):  # side: -1 screen-left arm, +1 right arm; dx outward
            return (side * sx + side * dx * L, sy + dy * L)

        idle = {-1: rel(-1, 0.06, 0.985), 1: rel(1, 0.06, 0.985)}
        h = dict(idle)
        if pose == "talking" or (pose == "idle" and speaking):
            amp = 1.0 if speaking else 0.25
            h[g] = rel(g, 0.42 + 0.05 * wob * amp, 0.42 + 0.06 * wob2 * amp)
        elif pose == "happy":
            h = {-1: rel(-1, 0.72, 0.30 + 0.03 * wob), 1: rel(1, 0.72, 0.30 + 0.03 * wob2)}
        elif pose == "surprised":
            h = {-1: (-0.78 * u, hc + 0.55 * u), 1: (0.78 * u, hc + 0.55 * u)}
        elif pose == "thinking":
            h = {g: (g * 0.5 * u, hc + 1.3 * u), -g: (g * 0.35 * u, sy + 1.25 * u)}
        elif pose == "pointing":
            h = {g: rel(g, 0.98, -0.12 + 0.02 * wob), -g: idle[-g]}
        elif pose == "waving":
            h = {g: rel(g, 0.50 + 0.12 * math.sin(t * 9), -0.62), -g: idle[-g]}
        elif pose == "arms_crossed":
            h = {-1: (0.55 * u, sy + 1.05 * u), 1: (-0.55 * u, sy + 1.2 * u)}
        elif pose == "shrug":
            h = {-1: rel(-1, 0.62, 0.40), 1: rel(1, 0.62, 0.40)}
        elif pose == "facepalm":
            h = {g: (g * 0.05 * u, hc - 0.35 * u), -g: idle[-g]}
        elif pose == "hands_on_hips":
            h = {-1: (-(r.hip + 0.12) * u, sk["hip_y"] - 0.25 * u), 1: ((r.hip + 0.12) * u, sk["hip_y"] - 0.25 * u)}
        return h, (sx, sy)

    def draw(self, cv, t, pose="idle", expr=None, speaking=False, mouth_open=0.0, look_dx=0.0, talk_pulse=0.0):
        s, r, u = self.s, self.rig, self.rig.u
        breath = math.sin(t * 2 * math.pi / 3.4 + self.phase)
        shrug = 1.0 if pose == "shrug" else 0.0
        sk = self.skel(shrug, breath)
        other_dir = self.facing if self.facing else (1 if look_dx >= 0 else -1)
        targets, (sx, sy) = self.hand_targets(pose, sk, t, speaking, other_dir)
        if self.hands is None or self.snap:
            self.hands = dict(targets)
        else:
            for k in (-1, 1):
                ox, oy = self.hands[k]; nx, ny = targets[k]
                self.hands[k] = (lerp(ox, nx, 0.22), lerp(oy, ny, 0.22))
        e = EXPR.get(expr or POSE_EXPR.get(pose, "neutral"), EXPR["neutral"])
        ev = np.array(e[:7], float)
        self.expr_v = ev if (self.expr_v is None or self.snap) else self.expr_v + (ev - self.expr_v) * 0.25
        kind = e[7]

        tilt = 2.2 * math.sin(t * 0.9 + self.phase) + (5 if pose == "thinking" else 0) + (-4 if pose == "shrug" else 0) \
            + (6 if pose == "facepalm" else 0)
        tilt *= -1 if self.facing < 0 else 1
        bob = -talk_pulse * 0.05 * u + 0.012 * u * breath

        cv.save()
        cv.translate(self.x, self.floor)
        cv.scale(self.scale, self.scale)
        # ground shadow
        oval(cv, 0, 0, 1.25 * u, 0.16 * u, fill(col("#000000", 55), blur=10))
        if self.lit:
            oval(cv, 0, 0, 0.8 * u, 0.07 * u, fill(col("#000000", 70), blur=4))
        if self.enter is not None and not self.snap:   # drop in + squash/stretch on landing
            d = t - self.enter
            if d < 0.2:
                cv.translate(0, -2.2 * u * (1 - max(0, d) / 0.2) ** 2); cv.scale(0.92, 1.1)
            else:
                sx_, sy_ = squash(t, self.enter + 0.2, 0.14, 20, 7); cv.scale(sx_, sy_)
        if self.hop:   # up while the rope passes under the feet (see _jump_rope), small squash on landing
            up = abs(math.sin(math.pi * t / self.hop[0])); cv.translate(0, -self.hop[1] * up / max(0.01, self.scale))
            k = max(0.0, 1 - up * 4); cv.scale(1 + 0.04 * k, 1 - 0.05 * k)
        if self.lit and talk_pulse:
            cv.scale(1 - 0.012 * talk_pulse, 1 + 0.02 * talk_pulse)
        hair = s.get("hair", {})
        hc = sk["head_cy"] + bob
        # back hair layers (behind body)
        self._hair_back(cv, hair, hc, tilt)
        self._legs(cv, sk)
        self._torso(cv, sk, breath)
        # neck
        rrect(cv, -0.24 * u, sk["sh_y"] - r.neck * u - 0.35 * u, 0.24 * u, sk["sh_y"] + 0.12 * u, 0.12 * u, fill(col(s["skin"], k=0.86)))
        # arms behind head? draw arms after torso
        arms_front_of_head = pose in ("facepalm", "thinking", "surprised")
        if not arms_front_of_head:
            self._arms(cv, sx, sy, pose)
        # head
        cv.save()
        cv.translate(0, sk["sh_y"] - r.neck * u * 0.5)
        cv.rotate(tilt)
        cv.translate(0, -(sk["sh_y"] - r.neck * u * 0.5))
        self._head(cv, hc, kind, mouth_open, look_dx, t, pose)
        self._braids_front(cv, hair, hc, sk, tilt, t)   # with the head, so the roots stay behind the ears
        cv.restore()
        if arms_front_of_head:
            self._arms(cv, sx, sy, pose)
        cv.restore()

    # ---- parts
    def _legs(self, cv, sk):
        s, r, u = self.s, self.rig, self.rig.u
        c = s.get("bottom", {}).get("color", "#333333")
        lw = 0.5 * u if r.kid else 0.56 * u
        for side in (-1, 1):
            x = side * (0.34 if r.kid else 0.38) * u
            rrect(cv, x - lw / 2, sk["hip_y"] - 0.2 * u, x + lw / 2, -0.12 * u, lw * 0.45, fill(col(c)))
            if self.outline: rrect(cv, x - lw / 2, sk["hip_y"] - 0.2 * u, x + lw / 2, -0.12 * u, lw * 0.45, stroke(col(c, k=0.55), 0.04 * u))
            oval(cv, x + side * 0.12 * u, -0.08 * u, 0.36 * u, 0.15 * u, fill(col(s.get("shoes", "#333333"))))
            oval(cv, x + side * 0.12 * u, -0.13 * u, 0.22 * u, 0.05 * u, fill(col("#FFFFFF", 60)))

    def _torso_path(self, sk):
        s, r, u = self.s, self.rig, self.rig.u
        top = s.get("top", {}); style = top.get("style", "tshirt")
        sw, sy = r.sw * u, sk["sh_y"]
        hem = sk["hip_y"] + (0.95 * u if style == "kurta" else 0.12 * u)
        hw = r.hip * u * (1.18 if style == "kurta" else 1.0)
        p = skia.Path()
        p.moveTo(-sw, sy + 0.35 * u)
        p.quadTo(-sw, sy, -sw + 0.4 * u, sy - 0.02 * u)
        p.lineTo(sw - 0.4 * u, sy - 0.02 * u)
        p.quadTo(sw, sy, sw, sy + 0.35 * u)
        p.quadTo(sw * 0.98, (sy + hem) / 2, hw, hem)
        p.quadTo(0, hem + 0.06 * u, -hw, hem)
        p.quadTo(-sw * 0.98, (sy + hem) / 2, -sw, sy + 0.35 * u)
        p.close()
        return p, hem

    def _torso(self, cv, sk, breath):
        s, u = self.s, self.rig.u
        top = s.get("top", {}); c = top.get("color", "#888888")
        p, hem = self._torso_path(sk)
        cv.drawPath(p, fill(col(c)))
        if self.lit:
            cel(cv, p, c, self.rim, shadow=0.8, spec=False)
        self._torso_p = p
        cv.save(); cv.clipPath(p, doAntiAlias=True)
        pat, pc = top.get("pattern"), top.get("pattern_color", "#FFFFFF")
        if pat == "dots":
            step = 0.34 * u
            for iy, y in enumerate(np.arange(sk["sh_y"], hem, step)):
                for x in np.arange(-2 * u, 2 * u, step):
                    oval(cv, x + (step / 2 if iy % 2 else 0), y, 0.045 * u, 0.045 * u, fill(col(pc, 200)))
        elif pat == "stripes":
            for x in np.arange(-2 * u, 2 * u, 0.32 * u):
                lin(cv, x, sk["sh_y"], x, hem, stroke(col(pc, 120), 0.06 * u))
        elif pat == "stripe_band":
            y = sk["sh_y"] + 0.9 * u
            rrect(cv, -2 * u, y, 2 * u, y + 0.28 * u, 0, fill(col(pc, 230)))
        # side shading for depth
        sh = fill(col('#000000')); sh.setShader(skia.GradientShader.MakeLinear([skia.Point(0.2 * u, 0), skia.Point(1.3 * u, 0)], [col("#000000", 0), col("#000000", 38)])); cv.drawRect(skia.Rect.MakeLTRB(0, sk["sh_y"] - u, 3 * u, hem + u), sh)
        cv.restore()
        if self.outline: cv.drawPath(p, stroke(col(c, k=0.55), 0.045 * u))
        # neckline
        y0 = sk["sh_y"] - 0.02 * u
        if top.get("style") == "kurta":
            pth = skia.Path(); pth.moveTo(-0.26 * u, y0); pth.lineTo(0, y0 + 0.5 * u); pth.lineTo(0.26 * u, y0)
            cv.drawPath(pth, fill(col(s["skin"], k=0.9)))
            cv.drawPath(pth, stroke(col(c, k=0.7), 0.05 * u))
            lin(cv, 0, y0 + 0.5 * u, 0, y0 + 1.1 * u, stroke(col(c, k=0.7), 0.04 * u))
        else:
            pth = skia.Path(); pth.moveTo(-0.3 * u, y0); pth.quadTo(0, y0 + 0.32 * u, 0.3 * u, y0)
            cv.drawPath(pth, fill(col(s["skin"], k=0.9)))
            cv.drawPath(pth, stroke(col(c, k=0.75), 0.07 * u))

    def _arms(self, cv, sx, sy, pose):
        s, r, u = self.s, self.rig, self.rig.u
        a, b = r.ua * u, r.fa * u
        top = s.get("top", {}); sleeve = col(top.get("color", "#888888"), k=0.94)
        skin = col(s["skin"])
        full_sleeve = top.get("style") == "kurta"
        for side in (-1, 1):
            S = np.array([side * sx, sy]); T = np.array(self.hands[side])
            d = T - S; dist = np.linalg.norm(d) + 1e-6
            dist_c = min(dist, a + b - 1)
            ang = math.atan2(d[1], d[0])
            cosA = clamp((a * a + dist_c * dist_c - b * b) / (2 * a * dist_c), -1, 1)
            A = math.acos(cosA)
            # elbow outward: pick the solution whose elbow x is further from the body centre
            e1 = S + a * np.array([math.cos(ang + A), math.sin(ang + A)])
            e2 = S + a * np.array([math.cos(ang - A), math.sin(ang - A)])
            E = e1 if e1[0] * side > e2[0] * side else e2
            H_ = S + (T - S) / dist * dist_c if dist > a + b - 1 else T
            w = r.arm_w * u
            ol = 0.09 * u if self.outline else 0.0
            if ol: lin(cv, *E, *H_, stroke(col(s["skin"], k=0.6), w * 0.9 + ol))
            if ol:
                lin(cv, *S, *E, stroke(col(top.get("color", "#888888"), k=0.55), w + ol))
                oval(cv, *H_, 0.22 * u + ol / 2, 0.22 * u + ol / 2, fill(col(s["skin"], k=0.6)))
            lin(cv, *E, *H_, stroke(skin, w * 0.9))
            lin(cv, *S, *E, stroke(sleeve, w))
            if full_sleeve:
                m = E + (H_ - E) * 0.62
                lin(cv, *E, *m, stroke(sleeve, w * 0.95))
                oval(cv, *m, w * 0.5, w * 0.5, fill(col(top.get("color", "#888888"), k=0.8)))
            oval(cv, *H_, 0.22 * u, 0.22 * u, fill(skin))
            if pose == "pointing" and side * (H_[0] - S[0]) > 0 and abs(H_[1] - S[1]) < 0.6 * (a + b):
                dirv = (H_ - E) / (np.linalg.norm(H_ - E) + 1e-6)
                F = H_ + dirv * 0.34 * u
                lin(cv, *H_, *F, stroke(skin, 0.1 * u))

    def _hair_back(self, cv, hair, hc, tilt):
        u = self.rig.u; c = col(hair.get("color", "#111111")); st = hair.get("style", "short")
        cv.save()
        if st in ("braids", "long", "ponytail"):
            oval(cv, 0, hc + 0.05 * u, 1.13 * u, 1.2 * u, fill(c))
        if st == "long":
            rrect(cv, -1.12 * u, hc, 1.12 * u, hc + 2.4 * u, 0.6 * u, fill(c))
        if st == "bun":
            oval(cv, 0, hc - 1.08 * u, 0.52 * u, 0.45 * u, fill(c))
            oval(cv, 0, hc + 0.02 * u, 1.1 * u, 1.18 * u, fill(c))
        if st == "ponytail":
            pth = skia.Path(); pth.moveTo(0.6 * u, hc - 0.6 * u)
            pth.cubicTo(1.6 * u, hc - 0.2 * u, 1.3 * u, hc + 1.4 * u, 0.9 * u, hc + 1.9 * u)
            pth.cubicTo(1.0 * u, hc + 1.0 * u, 0.9 * u, hc, 0.4 * u, hc - 0.4 * u); pth.close()
            cv.drawPath(pth, fill(c))
        cv.restore()

    def _braids_front(self, cv, hair, hc, sk, tilt, t=0.0):
        """Two plaits that start behind the ears (under the side locks) and fall over the shoulders: one
        tapered rope each with woven chevrons, a soft shine, a ribbon and a small tuft at the end."""
        if hair.get("style") != "braids":
            return
        u = self.rig.u; base = hair.get("color", "#111111"); c = col(base); rib = col(hair.get("ribbon", "#E0303F"))
        light, dark = col(base, k=2.3), col(base, k=0.6)
        swing = 0.05 * u * math.sin(t * 1.3 + self.phase)
        for side in (-1, 1):
            x0, y0, L = side * 1.04 * u, hc + 0.5 * u, 1.95 * u
            def ctr(f):   # centre line: out over the shoulder, then straight down, tiny swing at the tip
                return x0 + side * 0.16 * u * math.sin(min(1, f * 2.2) * math.pi / 2) + swing * f * f, y0 + f * L
            def wid(f):
                return 0.23 * u * (1 - 0.38 * f)
            n = 24; left, right = [], []
            for i in range(n + 1):
                f = i / n; x, y = ctr(f); w = wid(f); left.append((x - w, y)); right.append((x + w, y))
            rope = skia.Path(); rope.moveTo(*left[0])
            for pt in left[1:]: rope.lineTo(*pt)
            for pt in reversed(right): rope.lineTo(*pt)
            rope.close(); cv.drawPath(rope, fill(c))
            segs = 7
            for i in range(segs):   # woven look: a lighter lobe per segment, alternating lean
                f0, f1 = (i + 0.15) / segs, (i + 0.95) / segs
                (xa, ya), (xb, yb) = ctr(f0), ctr(f1); w = wid((f0 + f1) / 2); lean = 1 if i % 2 else -1
                lobe = skia.Path(); lobe.moveTo(xa - lean * w * 0.75, ya)
                lobe.quadTo(xa + lean * w * 0.9, ya + (yb - ya) * 0.2, xb + lean * w * 0.55, yb)
                lobe.quadTo(xa - lean * w * 0.2, ya + (yb - ya) * 0.75, xa - lean * w * 0.75, ya)
                cv.drawPath(lobe, fill(skia.ColorSetA(light, 120)))
                cv.drawPath(lobe, stroke(dark, 0.025 * u))
            if self.outline: cv.drawPath(rope, stroke(dark, 0.035 * u))
            bx, by = ctr(1.0); by += 0.04 * u
            tuft = skia.Path(); tuft.moveTo(bx - 0.1 * u, by)   # little flared end below the tie
            tuft.quadTo(bx - 0.17 * u, by + 0.2 * u, bx - 0.08 * u, by + 0.3 * u); tuft.lineTo(bx, by + 0.22 * u)
            tuft.lineTo(bx + 0.08 * u, by + 0.3 * u); tuft.quadTo(bx + 0.17 * u, by + 0.2 * u, bx + 0.1 * u, by); tuft.close()
            cv.drawPath(tuft, fill(c))
            for d in (-1, 1):
                bow = skia.Path(); bow.moveTo(bx, by)
                bow.quadTo(bx + d * 0.2 * u, by - 0.2 * u, bx + d * 0.3 * u, by - 0.1 * u)
                bow.lineTo(bx + d * 0.3 * u, by + 0.1 * u); bow.quadTo(bx + d * 0.2 * u, by + 0.2 * u, bx, by); bow.close()
                cv.drawPath(bow, fill(rib))
            oval(cv, bx, by, 0.075 * u, 0.075 * u, fill(col(hair.get("ribbon", "#E0303F"), k=0.8)))

    def _head(self, cv, hc, kind, mouth_open, look_dx, t, pose):
        s, r, u = self.s, self.rig, self.rig.u
        skin = s["skin"]; hair = s.get("hair", {}); hcol = hair.get("color", "#111111")
        turn = 0.28 * self.facing
        fx = turn * 0.22 * u          # features shift toward facing side
        # ears
        for side in (-1, 1):
            ex = side * 1.0 * u - turn * 0.08 * u
            oval(cv, ex, hc + 0.12 * u, 0.2 * u, 0.25 * u, fill(col(skin, k=0.93)))
            if s.get("earrings"):
                oval(cv, ex, hc + 0.42 * u, 0.07 * u, 0.07 * u, fill(col(s["earrings"])))
        # face
        face = skia.Path()
        face.moveTo(-1.0 * u, hc)
        face.cubicTo(-1.02 * u, hc - 1.38 * u, 1.02 * u, hc - 1.38 * u, 1.0 * u, hc)
        face.cubicTo(0.98 * u, hc + 0.85 * u, 0.5 * u, hc + 1.18 * u, 0, hc + 1.18 * u)
        face.cubicTo(-0.5 * u, hc + 1.18 * u, -0.98 * u, hc + 0.85 * u, -1.0 * u, hc)
        face.close()
        cv.drawPath(face, fill(col(skin)))
        if self.lit:
            cel(cv, face, skin, self.rim, shadow=0.86, spec=False, rim_w=0.07 * u)
            oval(cv, -0.45 * u + fx, hc - 0.55 * u, 0.32 * u, 0.16 * u, fill(col("#FFFFFF", 40), blur=0.08 * u))
        if self.outline: cv.drawPath(face, stroke(col(skin, k=0.6), 0.045 * u))
        cv.save(); cv.clipPath(face, doAntiAlias=True)
        oval(cv, -turn * 1.6 * u - 0.9 * u * (1 if self.facing >= 0 else -1) * (abs(self.facing) > 0), hc + 0.2 * u, 0.5 * u, 1.4 * u,
             fill(col("#000000", 22 if self.facing else 0), blur=20))
        if s.get("stubble"):
            jaw = skia.Path()
            jaw.moveTo(-0.95 * u, hc + 0.3 * u)
            jaw.cubicTo(-0.9 * u, hc + 1.3 * u, 0.9 * u, hc + 1.3 * u, 0.95 * u, hc + 0.3 * u)
            jaw.quadTo(0.5 * u, hc + 0.55 * u, 0.25 * u, hc + 0.55 * u)
            jaw.quadTo(0, hc + 0.75 * u, -0.25 * u, hc + 0.55 * u)
            jaw.quadTo(-0.5 * u, hc + 0.55 * u, -0.95 * u, hc + 0.3 * u); jaw.close()
            cv.drawPath(jaw, fill(col(hcol, 45), blur=3))
        cv.restore()

        br, ba, lid_up, lid_low, smile, mw, open_base = self.expr_v
        if s.get("blush") or kind in ("laugh",):
            for side in (-1, 1):
                oval(cv, side * 0.6 * u + fx, hc + 0.55 * u, 0.2 * u, 0.12 * u, fill(col("#FF6B6B", 70), blur=6))
        # eyes
        bl = self.blink(t)
        gaze = clamp(look_dx, -1, 1) * 0.07 * u + math.sin(t * 0.7 + self.phase) * 0.01 * u
        gaze_y = -0.06 * u if kind == "thinking" else 0
        for side in (-1, 1):
            ex = side * 0.42 * u + fx
            far = (side * self.facing) < 0
            rx = r.eye_rx * u * (0.9 if far and self.facing else 1.0)
            ry = r.eye_ry * u * (1 + 0.12 * max(0, br - 0.6))
            ey = hc + 0.1 * u
            lid = clamp(max(lid_up, bl))
            if pose == "facepalm":
                lid = max(lid, 0.6)
            self._eye(cv, ex, ey, rx, ry, gaze + (side * -0.01 * u), gaze_y, lid, lid_low, skin)
            # brows
            by = ey - ry - 0.16 * u - br * 0.16 * u
            if kind == "thinking" and side == (1 if self.facing >= 0 else -1):
                by -= 0.1 * u
            inner = side * -1
            p = skia.Path()
            x_in, x_out = ex + inner * 0.2 * u * -1 * -1, ex - inner * 0.22 * u
            x_in = ex - side * 0.2 * u; x_out = ex + side * 0.24 * u
            p.moveTo(x_in, by + ba * 0.12 * u)
            p.quadTo(ex, by - 0.08 * u, x_out, by + 0.04 * u - ba * 0.04 * u)
            cv.drawPath(p, stroke(col(hcol), 0.11 * u))
        # glasses
        if s.get("glasses"):
            g = stroke(col(s["glasses"]), 0.055 * u)
            for side in (-1, 1):
                ex = side * 0.42 * u + fx
                rrect(cv, ex - 0.32 * u, hc - 0.18 * u, ex + 0.32 * u, hc + 0.36 * u, 0.12 * u, g)
            lin(cv, -0.1 * u + fx, hc + 0.02 * u, 0.1 * u + fx, hc + 0.02 * u, g)
            lin(cv, -0.74 * u + fx, hc + 0.0 * u, -0.98 * u, hc - 0.02 * u, g)
            lin(cv, 0.74 * u + fx, hc + 0.0 * u, 0.98 * u, hc - 0.02 * u, g)
            for side in (-1, 1):
                ex = side * 0.42 * u + fx
                lin(cv, ex - 0.18 * u, hc - 0.08 * u, ex - 0.06 * u, hc - 0.12 * u, stroke(col("#FFFFFF", 90), 0.03 * u))
        # nose
        np_ = skia.Path(); nx = fx * 1.3
        np_.moveTo(nx - 0.08 * u, hc + 0.48 * u); np_.quadTo(nx, hc + 0.56 * u, nx + 0.08 * u, hc + 0.48 * u)
        cv.drawPath(np_, stroke(col(skin, k=0.72), 0.05 * u))
        if s.get("bindi"):
            oval(cv, fx, hc - 0.32 * u, 0.055 * u, 0.055 * u, fill(col(s["bindi"])))
        # mouth
        o = clamp(max(mouth_open, open_base))
        my = hc + 0.8 * u
        if s.get("mustache"):
            mp = skia.Path(); mx = fx * 1.2
            mp.moveTo(mx - 0.32 * u, my - 0.06 * u)
            mp.quadTo(mx - 0.15 * u, my - 0.26 * u, mx, my - 0.15 * u)
            mp.quadTo(mx + 0.15 * u, my - 0.26 * u, mx + 0.32 * u, my - 0.06 * u)
            mp.quadTo(mx, my - 0.1 * u, mx - 0.32 * u, my - 0.06 * u); mp.close()
            cv.drawPath(mp, fill(col(hcol)))
        self._mouth(cv, fx * 1.2, my, o, smile, mw, kind)
        # front hair
        self._hair_front(cv, hair, hc, turn)

    def _eye(self, cv, ex, ey, rx, ry, gx, gy, lid, lid_low, skin):
        u = self.rig.u
        o = skia.Path(); o.addOval(skia.Rect.MakeLTRB(ex - rx, ey - ry, ex + rx, ey + ry))
        cv.save(); cv.clipPath(o, doAntiAlias=True)
        cv.drawPath(o, fill(col("#FFFFFF")))
        ir = rx * 0.66
        oval(cv, ex + gx, ey + gy + 0.02 * u, ir, ir * 1.08, fill(col("#3B2416")))
        oval(cv, ex + gx, ey + gy + 0.02 * u, ir * 0.55, ir * 0.6, fill(col("#120A06")))
        oval(cv, ex + gx - ir * 0.35, ey + gy - ir * 0.35, ir * 0.28, ir * 0.28, fill(col("#FFFFFF")))
        oval(cv, ex + gx + ir * 0.3, ey + gy + ir * 0.3, ir * 0.12, ir * 0.12, fill(col("#FFFFFF", 200)))
        lid_y = ey - ry + 2 * ry * lid
        if lid > 0.01:
            cv.drawRect(skia.Rect.MakeLTRB(ex - rx - 2, ey - ry - 2, ex + rx + 2, lid_y), fill(col(skin, k=0.97)))
        low_y = ey + ry - 2 * ry * lid_low
        if lid_low > 0.01:
            cv.drawRect(skia.Rect.MakeLTRB(ex - rx - 2, low_y, ex + rx + 2, ey + ry + 2), fill(col(skin, k=0.97)))
        cv.restore()
        # outline of visible part + lid edge
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(ex - rx - 10, lid_y, ex + rx + 10, low_y))
        cv.drawPath(o, stroke(col("#2A1A12"), 0.05 * u))
        cv.restore()
        dark = stroke(col("#24150E"), 0.075 * u)
        if lid > 0.02:
            yy = clamp((lid_y - ey) / ry, -0.999, 0.999)
            hw = rx * math.sqrt(1 - yy * yy) + 0.02 * u
            p = skia.Path(); p.moveTo(ex - hw, lid_y)
            p.quadTo(ex, lid_y + (0.12 * u if lid > 0.85 else 0.03 * u), ex + hw, lid_y)
            cv.drawPath(p, dark)
        else:
            p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(ex - rx, ey - ry, ex + rx, ey + ry), 195, 150)
            cv.drawPath(p, dark)

    def _mouth(self, cv, mx, my, o, smile, mw, kind):
        u = self.rig.u
        w = 0.25 * u * mw
        dark = col("#4A1414"); line = stroke(col("#3A1010"), 0.055 * u)
        if kind == "o" and o > 0.05:
            rx, ry = w * 0.55, 0.1 * u + o * 0.18 * u
            oval(cv, mx, my + ry * 0.4, rx, ry, fill(dark))
            oval(cv, mx, my + ry * 0.9, rx * 0.6, ry * 0.4, fill(col("#E26D7A")))
            oval(cv, mx, my + ry * 0.4, rx, ry, line)
            return
        if o < 0.06:
            p = skia.Path()
            if kind == "side":
                p.moveTo(mx - w * 0.6, my + 0.03 * u); p.quadTo(mx + w * 0.2, my, mx + w * 0.9, my - 0.06 * u)
            elif kind == "smirk":
                p.moveTo(mx - w * 0.8, my + 0.02 * u); p.quadTo(mx + w * 0.2, my + 0.08 * u, mx + w, my - 0.1 * u)
            else:
                p.moveTo(mx - w, my - smile * 0.05 * u); p.quadTo(mx, my + smile * 0.16 * u, mx + w, my - smile * 0.05 * u)
            cv.drawPath(p, line)
            return
        h = 0.06 * u + o * 0.3 * u
        top_c = my - 0.02 * u + (0.05 * u * smile)
        p = skia.Path()
        p.moveTo(mx - w, my - smile * 0.04 * u)
        p.quadTo(mx, top_c, mx + w, my - smile * 0.04 * u)
        p.quadTo(mx + w * 0.4, my + h * 1.5, mx, my + h * 1.45)
        p.quadTo(mx - w * 0.4, my + h * 1.5, mx - w, my - smile * 0.04 * u)
        p.close()
        cv.drawPath(p, fill(dark))
        cv.save(); cv.clipPath(p, doAntiAlias=True)
        if o > 0.25:
            cv.drawRect(skia.Rect.MakeLTRB(mx - w, my - 0.2 * u, mx + w, top_c + 0.06 * u + 0.02 * u), fill(col("#FFFFFF")))
        oval(cv, mx, my + h * 1.45, w * 0.6, h * 0.55, fill(col("#E26D7A")))
        cv.restore()
        cv.drawPath(p, line)

    def _hair_front(self, cv, hair, hc, turn):
        u = self.rig.u; c = col(hair.get("color", "#111111")); st = hair.get("style", "short")
        sh = turn * 0.15 * u
        p = skia.Path()
        if st == "short":
            p.moveTo(-1.03 * u, hc + 0.1 * u)
            p.cubicTo(-1.25 * u, hc - 1.55 * u, 1.25 * u, hc - 1.55 * u, 1.03 * u, hc + 0.1 * u)
            p.lineTo(0.92 * u, hc - 0.18 * u)
            p.quadTo(0.55 * u + sh, hc - 0.55 * u, 0.1 * u + sh, hc - 0.55 * u)
            p.quadTo(-0.1 * u + sh, hc - 0.72 * u, -0.45 * u + sh, hc - 0.52 * u)
            p.quadTo(-0.8 * u, hc - 0.45 * u, -0.92 * u, hc - 0.15 * u)
            p.close()
        elif st in ("braids", "long"):   # crown + soft side-swept fringe + side locks over the ears down to the cheeks
            p.moveTo(-1.15 * u, hc + 0.72 * u)
            p.cubicTo(-1.36 * u, hc - 1.7 * u, 1.36 * u, hc - 1.7 * u, 1.15 * u, hc + 0.72 * u)
            p.quadTo(1.04 * u, hc + 0.78 * u, 0.95 * u, hc + 0.64 * u)
            p.quadTo(1.0 * u, hc + 0.1 * u, 0.88 * u, hc - 0.3 * u)
            p.quadTo(0.78 * u, hc - 0.62 * u, 0.3 * u + sh, hc - 0.68 * u)   # side part on the right
            p.cubicTo(-0.1 * u + sh, hc - 0.5 * u, -0.55 * u, hc - 0.5 * u, -0.86 * u, hc - 0.08 * u)   # fringe sweeps left
            p.quadTo(-1.0 * u, hc + 0.2 * u, -0.95 * u, hc + 0.64 * u)
            p.quadTo(-1.04 * u, hc + 0.78 * u, -1.15 * u, hc + 0.72 * u)
            p.close()
        elif st in ("ponytail", "bun"):
            p.moveTo(-1.06 * u, hc + 0.35 * u)
            p.cubicTo(-1.28 * u, hc - 1.6 * u, 1.28 * u, hc - 1.6 * u, 1.06 * u, hc + 0.35 * u)
            p.lineTo(0.9 * u, hc + 0.2 * u)
            p.quadTo(0.85 * u, hc - 0.45 * u, 0.35 * u + sh, hc - 0.62 * u)   # side part on the right
            p.quadTo(-0.35 * u + sh, hc - 0.45 * u, -0.92 * u, hc + 0.2 * u)   # sweep across forehead
            p.close()
        cv.drawPath(p, fill(c))
        # shine
        sp = skia.Path(); sp.moveTo(-0.55 * u, hc - 0.95 * u); sp.quadTo(0, hc - 1.18 * u, 0.5 * u, hc - 0.98 * u)
        cv.drawPath(sp, stroke(col(hair.get("color", "#111111"), k=3.2), 0.07 * u))


# ------------------------------------------------------------------ backgrounds (vector, recorded once)

def _window(cv, x0, y0, x1, y1, time, frame="#F4E9D8"):
    sky = {"evening": ("#2E3A7A", "#F28C6B"), "night": ("#0B1433", "#26346B"), "day": ("#7EC8F0", "#D9F1FF")}[time]
    p = fill(col('#000000')); p.setShader(vgrad(y0, y1, col(sky[0]), col(sky[1])))
    cv.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), p)
    rng = np.random.default_rng(3)
    # skyline
    x = x0
    while x < x1:
        bw = rng.uniform(50, 110); bh = rng.uniform(0.25, 0.6) * (y1 - y0)
        cbase = "#1E2547" if time != "day" else "#9FB3C8"
        cv.drawRect(skia.Rect.MakeLTRB(x, y1 - bh, x + bw, y1), fill(col(cbase)))
        if time != "day":
            for wy in np.arange(y1 - bh + 12, y1 - 8, 22):
                for wx in np.arange(x + 8, x + bw - 10, 18):
                    if rng.random() < 0.45:
                        cv.drawRect(skia.Rect.MakeLTRB(wx, wy, wx + 8, wy + 10), fill(col("#FFD27A", 230)))
        x += bw + rng.uniform(2, 12)
    if time == "night":
        oval(cv, x1 - 70, y0 + 70, 28, 28, fill(col("#FFF4C2")))
        for _ in range(14):
            oval(cv, rng.uniform(x0, x1), rng.uniform(y0, y0 + (y1 - y0) * 0.4), 2.5, 2.5, fill(col("#FFFFFF", 200)))
    if frame:
        fr = stroke(col(frame), 22, skia.Paint.kSquare_Cap)
        cv.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), fr)
        lin(cv, (x0 + x1) / 2, y0, (x0 + x1) / 2, y1, stroke(col(frame), 14))


def bg_room(cv, W, H, time="evening", wall="#F3C9A5", floor="#9C6B4A", kind="living"):
    p = fill(col('#000000')); p.setShader(vgrad(0, H * 0.78, col(wall, k=1.04), col(wall, k=0.9)))
    cv.drawRect(skia.Rect.MakeLTRB(0, 0, W, H * 0.8), p)
    fp = fill(col('#000000')); fp.setShader(vgrad(H * 0.8, H, col(floor), col(floor, k=0.8)))
    cv.drawRect(skia.Rect.MakeLTRB(0, H * 0.8, W, H), fp)
    for x in np.arange(-200, W + 200, 140):
        lin(cv, x, H * 0.8, x - 120, H, stroke(col(floor, k=0.85), 3))
    cv.drawRect(skia.Rect.MakeLTRB(0, H * 0.8 - 14, W, H * 0.8), fill(col(wall, k=0.75)))
    if kind == "living":
        _window(cv, 90, 330, 520, 900, time)
        # curtains
        for cx in (55, 555):
            cp = skia.Path(); cp.moveTo(cx - 60, 300); cp.lineTo(cx + 60, 300); cp.quadTo(cx + 30, 650, cx + 70, 1000)
            cp.lineTo(cx - 70, 1000); cp.quadTo(cx - 30, 650, cx - 60, 300); cp.close()
            cv.drawPath(cp, fill(col("#C0392B", k=0.9)))
        lin(cv, 0, 300, 640, 300, stroke(col("#6B4A2B"), 10))
        # frame + wall clock
        rrect(cv, 640, 340, 900, 550, 10, fill(col("#FFFFFF")))
        rrect(cv, 658, 358, 882, 532, 6, fill(col("#7FB6A4")))
        mp = skia.Path(); mp.moveTo(658, 532); mp.lineTo(740, 430); mp.lineTo(800, 490); mp.lineTo(840, 450); mp.lineTo(882, 532); mp.close()
        cv.drawPath(mp, fill(col("#3E7C68")))
        oval(cv, 975, 440, 52, 52, fill(col("#FFFFFF"))); oval(cv, 975, 440, 52, 52, stroke(col("#6B4A2B"), 8))
        lin(cv, 975, 440, 975, 408, stroke(col("#222222"), 5)); lin(cv, 975, 440, 998, 448, stroke(col("#222222"), 5))
        # sofa behind
        rrect(cv, 560, 1150, 1100, 1470, 40, fill(col("#5B6FA8")))
        rrect(cv, 540, 1330, 1120, 1560, 36, fill(col("#4E5F92")))
        # lamp + glow
        oval(cv, 130, 1050, 260, 260, fill(col("#FFE3A3", 70), blur=60))
        lin(cv, 130, 1060, 130, 1530, stroke(col("#3A2A1E"), 10))
        lp = skia.Path(); lp.moveTo(70, 1060); lp.lineTo(190, 1060); lp.lineTo(160, 960); lp.lineTo(100, 960); lp.close()
        cv.drawPath(lp, fill(col("#FFF1C9")))
        # plant
        rrect(cv, 930, 1380, 1040, 1530, 14, fill(col("#C46A3E")))
        for a in range(-60, 61, 24):
            x2 = 985 + 140 * math.sin(math.radians(a)); y2 = 1380 - 170 * math.cos(math.radians(a))
            lp = skia.Path(); lp.moveTo(985, 1385); lp.quadTo((985 + x2) / 2 - 30, (1385 + y2) / 2, x2, y2)
            lp.quadTo((985 + x2) / 2 + 30, (1385 + y2) / 2, 985, 1385)
            cv.drawPath(lp, fill(col("#3F8F4E")))
        # rug
        oval(cv, W / 2, H * 0.9, 470, 90, fill(col("#D9A441")))
        oval(cv, W / 2, H * 0.9, 400, 64, stroke(col("#B5432F"), 10))
    elif kind == "kitchen":
        for y in np.arange(700, H * 0.8, 70):
            lin(cv, 0, y, W, y, stroke(col(wall, k=0.86), 3))
        for x in np.arange(0, W, 70):
            lin(cv, x, 700, x, H * 0.8 - 300, stroke(col(wall, k=0.86), 3))
        rrect(cv, 40, 260, 1040, 560, 14, fill(col("#8C5A3C")))
        for x in (40, 290, 540, 790):
            rrect(cv, x + 12, 274, x + 238, 546, 10, fill(col("#A06C4A")))
            oval(cv, x + 210, 410, 8, 8, fill(col("#E8C07A")))
        _window(cv, 640, 600, 1000, 950, time, frame="#FFFFFF")
        rrect(cv, 0, 1180, W, 1260, 8, fill(col("#D8D2C4")))
        cv.drawRect(skia.Rect.MakeLTRB(0, 1260, W, H * 0.8), fill(col("#7A4E35")))
        # pressure cooker + steel dabba
        rrect(cv, 160, 1060, 330, 1180, 30, fill(col("#B9C0C7")))
        rrect(cv, 205, 1030, 285, 1065, 10, fill(col("#3A3A3A")))
        lin(cv, 330, 1100, 420, 1080, stroke(col("#2A2A2A"), 14))
        for i, x in enumerate((420, 480, 540)):
            rrect(cv, x, 1110 - i * 4, x + 50, 1180, 8, fill(col("#CFD5DA", k=1 - 0.05 * i)))
    elif kind == "bedroom":
        _window(cv, 640, 360, 980, 820, time)
        for (x, y) in [(140, 300), (300, 420), (480, 260), (220, 560), (420, 640), (90, 760)]:
            _star(cv, x, y, 22, col("#E9F7A8", 220))
        rrect(cv, 40, 1180, 760, 1560, 30, fill(col("#E6D3B3")))
        rrect(cv, 60, 1060, 330, 1250, 40, fill(col("#FFFFFF")))
        rrect(cv, 40, 1300, 760, 1560, 30, fill(col("#6C8FD6")))
        oval(cv, 900, 1240, 120, 120, fill(col("#FFE9A8", 90), blur=40))
        oval(cv, 900, 1240, 52, 52, fill(col("#FFF1C2")))


def _star(cv, x, y, r, c):
    p = skia.Path()
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
        (p.moveTo if i == 0 else p.lineTo)(x + rr * math.cos(a), y + rr * math.sin(a))
    p.close(); cv.drawPath(p, fill(c))


def bg_balcony(cv, W, H, time="night", **k):
    p = fill(col('#000000')); p.setShader(vgrad(0, H, col("#0B1433"), col("#3B3F7A")))
    cv.drawRect(skia.Rect.MakeLTRB(0, 0, W, H), p)
    _window(cv, -20, -20, W + 20, 1250, "night", frame=None)
    cv.drawRect(skia.Rect.MakeLTRB(0, 1250, W, H), fill(col("#6E6A66")))
    for x in np.arange(0, W, 120):
        lin(cv, x, 1250, x - 80, H, stroke(col("#5E5A56"), 3))
    for x in (120, 960):
        rrect(cv, x - 60, 1380, x + 60, 1520, 12, fill(col("#B5603A")))
        oval(cv, x, 1330, 110, 90, fill(col("#3F8F4E")))


def bg_balcony_fg(cv, W, H):
    y = 1330
    cv.drawRect(skia.Rect.MakeLTRB(0, y, W, y + 22), fill(col("#2B2B33")))
    for x in np.arange(10, W, 60):
        lin(cv, x, y, x, H, stroke(col("#2B2B33"), 9))
    for i, x in enumerate(np.arange(30, W, 70)):
        oval(cv, x, y + 30 + 12 * math.sin(i), 9, 9, fill(col("#FFD66B", 230)))
        oval(cv, x, y + 30 + 12 * math.sin(i), 24, 24, fill(col("#FFD66B", 60), blur=10))


def table_fg(cv, W, H):
    y = 1390
    rrect(cv, -40, y, W + 40, y + 60, 18, fill(col("#8A5634")))
    cv.drawRect(skia.Rect.MakeLTRB(-40, y + 50, W + 40, H), fill(col("#74472A")))
    # steel plate + glass
    oval(cv, 300, y + 18, 120, 26, fill(col("#C9CED3")))
    oval(cv, 300, y + 18, 86, 18, fill(col("#E3B04B")))
    rrect(cv, 760, y - 120, 840, y + 20, 10, fill(col("#E8EEF3", 200)))
    rrect(cv, 766, y - 70, 834, y + 14, 8, fill(col("#7A4A2E")))


def bg_stage(cv, W, H, tint="#2B2620", floor_y=1440, **k):
    p = fill(col("#000000")); p.setShader(vgrad(0, H, col(tint, k=1.1), col(tint, k=0.45)))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    sp = fill(col("#000000")); sp.setShader(rgrad(W / 2, 640, 760, col(tint, 255, 2.1), col(tint, 0)))
    cv.drawRect(skia.Rect.MakeWH(W, H), sp)
    for x, w, a in [(150, 120, 22), (330, 80, 16), (560, 150, 20), (760, 90, 14), (900, 130, 18)]:
        cv.drawRect(skia.Rect.MakeLTRB(x, 0, x + w, floor_y), fill(col("#FFE8C8", a), blur=30))
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y, W, H), fill(col(tint, k=0.32)))
    lin(cv, 0, floor_y, W, floor_y, stroke(col("#55607A"), 3))
    oval(cv, W / 2, floor_y + 30, 420, 60, fill(col("#FFE8C8", 26), blur=30))
    rng = np.random.default_rng(5)
    for _ in range(26):
        oval(cv, rng.uniform(0, W), rng.uniform(150, floor_y), 2.2, 2.2, fill(col("#FFFFFF", 70)))


def bg_sky(cv, W, H, floor_y=1440, **k):
    """Bright payoff scene: day sky, sun, clouds, grass. The reference reels cut from the dark stage
    to this when the answer lands."""
    p = fill(col("#000000")); p.setShader(vgrad(0, floor_y, col("#4FB3F2"), col("#CFEFFF")))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    oval(cv, W - 190, 380, 210, 210, fill(col("#FFF3B0", 90), blur=50))
    oval(cv, W - 190, 380, 92, 92, fill(col("#FFE066")))
    for i in range(12):
        a = i * math.pi / 6
        lin(cv, W - 190 + 118 * math.cos(a), 380 + 118 * math.sin(a), W - 190 + 150 * math.cos(a), 380 + 150 * math.sin(a),
            stroke(col("#FFE066"), 10))
    for (cx, cy, s) in [(210, 560, 1.0), (560, 330, 0.7), (380, 860, 0.8)]:
        for dx, dy, r in [(-60, 10, 52), (0, -18, 66), (64, 8, 50), (0, 22, 56)]:
            oval(cv, cx + dx * s, cy + dy * s, r * s, r * s, fill(col("#FFFFFF", 235)))
    hp = skia.Path(); hp.moveTo(0, floor_y - 40); hp.quadTo(W * 0.3, floor_y - 170, W * 0.62, floor_y - 60)
    hp.quadTo(W * 0.85, floor_y - 10, W, floor_y - 110); hp.lineTo(W, H); hp.lineTo(0, H); hp.close()
    cv.drawPath(hp, fill(col("#7BCB5A")))
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y, W, H), fill(col("#5DB548")))
    lin(cv, 0, floor_y, W, floor_y, stroke(col("#4A9A3A"), 4))
    rng = np.random.default_rng(9)
    for _ in range(40):
        x, y = rng.uniform(0, W), rng.uniform(floor_y + 20, H - 40)
        lin(cv, x, y, x - 6, y - 22, stroke(col("#3F8F34"), 4)); lin(cv, x, y, x + 6, y - 20, stroke(col("#3F8F34"), 4))
    for _ in range(9):
        x, y = rng.uniform(40, W - 40), rng.uniform(floor_y + 40, H - 120)
        for j in range(5):
            a = j * 2 * math.pi / 5
            oval(cv, x + 10 * math.cos(a), y + 10 * math.sin(a), 8, 8, fill(col(["#FFFFFF", "#FFD23F", "#FF8FB1"][_ % 3])))
        oval(cv, x, y, 6, 6, fill(col("#F59E0B")))


FUN = {"yellow": "#FFC93C", "coral": "#FF6B5B", "mint": "#3DDC97", "sky": "#4FC3F7", "lilac": "#B38CFF"}   # Growth Works play colours


def _twinkle(cv, x, y, s, c):
    pth = skia.Path(); pth.moveTo(x, y - s * 2); pth.quadTo(x, y, x + s * 2, y); pth.quadTo(x, y, x, y + s * 2); pth.quadTo(x, y, x - s * 2, y); pth.quadTo(x, y, x, y - s * 2)
    cv.drawPath(pth, fill(c))


def _confetti(cv, W, top, bottom, seed=5, n=38, alpha=230):
    rng = np.random.default_rng(seed); cs = list(FUN.values())
    for i in range(n):
        x, y = rng.uniform(30, W - 30), rng.uniform(top, bottom); c = col(cs[i % len(cs)], alpha); r = rng.uniform(7, 13)
        kind = i % 3
        if kind == 0:
            oval(cv, x, y, r, r, fill(c))
        elif kind == 1:
            cv.save(); cv.translate(x, y); cv.rotate(rng.uniform(0, 180)); rrect(cv, -r * 1.3, -r * 0.45, r * 1.3, r * 0.45, 3, fill(c)); cv.restore()
        else:
            _twinkle(cv, x, y, r * 0.8, c)


def bg_night_sky(cv, W, H, floor_y=1440, **k):
    """Growth Works night: the logo's navy sky with a silver crescent, plus playful colour: yellow / mint /
    coral stars, a coral planet with a yellow ring, a little mint planet, soft hills."""
    p = fill(col("#000000")); p.setShader(vgrad(0, floor_y, col("#00003F"), col("#0A0A8A")))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    rng = np.random.default_rng(21); cs = ["#DDE2EA", "#DDE2EA", FUN["yellow"], FUN["mint"], FUN["sky"], FUN["coral"]]
    for i in range(80):
        r = rng.uniform(1.6, 4.2); oval(cv, rng.uniform(0, W), rng.uniform(120, floor_y - 200), r, r, fill(col(cs[i % len(cs)], int(rng.uniform(120, 240)))))
    for (x, y, s, c) in [(150, 330, 16, FUN["yellow"]), (930, 610, 13, FUN["mint"]), (260, 1040, 11, FUN["coral"]), (860, 1180, 9, FUN["sky"])]:
        _twinkle(cv, x, y, s, col(c))
    from .toon2d_props import moon_swirl
    moon_swirl(cv, 200, 400, 74, col("#DDE2EA"), glow=col("#DDE2EA"), swirl=False)   # left: the lock badge sits top-right
    oval(cv, 920, 780, 70, 70, fill(col(FUN["coral"], 60), blur=30))
    oval(cv, 920, 780, 40, 40, fill(col(FUN["coral"]))); oval(cv, 908, 768, 12, 9, fill(col("#FFFFFF", 90)))
    cv.save(); cv.translate(920, 780); cv.rotate(-14); oval(cv, 0, 0, 72, 15, stroke(col(FUN["yellow"]), 7)); cv.restore()
    oval(cv, 140, 1130, 22, 22, fill(col(FUN["mint"]))); oval(cv, 133, 1123, 7, 5, fill(col("#FFFFFF", 110)))
    hp = skia.Path(); hp.moveTo(0, floor_y - 60); hp.quadTo(W * 0.35, floor_y - 190, W * 0.7, floor_y - 70)
    hp.quadTo(W * 0.9, floor_y - 20, W, floor_y - 120); hp.lineTo(W, H); hp.lineTo(0, H); hp.close()
    cv.drawPath(hp, fill(col("#000060")))
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y, W, H), fill(col("#00003A")))
    lin(cv, 0, floor_y, W, floor_y, stroke(col("#2A2AB0"), 3))


def bg_navy_play(cv, W, H, floor_y=1440, **k):
    """Growth Works explainer board: navy base with big soft colour glows (coral, mint, sky, yellow),
    a faint dot grid and a few confetti bits, so the diagram scenes feel bright and friendly, not clinical."""
    p = fill(col("#000000")); p.setShader(vgrad(0, H, col("#0A0F8F"), col("#00004F")))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    for (x, y, r, c) in [(120, 700, 300, FUN["coral"]), (980, 980, 340, FUN["mint"]), (900, 380, 260, FUN["sky"]), (160, 1500, 300, FUN["yellow"])]:
        oval(cv, x, y, r, r, fill(col(c, 60), blur=90))
    for yy in range(640, floor_y + 200, 64):
        for xx in range(32, W, 64):
            oval(cv, xx, yy, 2.4, 2.4, fill(col("#FFFFFF", 34)))
    _confetti(cv, W, 600, 1500, seed=9, n=18, alpha=170)
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y + 120, W, H), fill(col("#00003A", 120)))


def bg_sky_play(cv, W, H, floor_y=1440, **k):
    """Growth Works payoff: a bright sunny morning: sky blue, a big yellow sun, white clouds, mint and
    green hills, confetti. Silver + navy stay in the logo strip, badge and pills on top."""
    p = fill(col("#000000")); p.setShader(vgrad(0, floor_y, col("#2E9BF0"), col("#BDE8FF")))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    sx, sy = W / 2, floor_y - 60
    oval(cv, sx, sy, 380, 380, fill(col("#FFE08A", 110), blur=70))
    for i in range(12):
        a = math.pi + (i + 0.5) * math.pi / 12
        lin(cv, sx + 230 * math.cos(a), sy + 230 * math.sin(a), sx + 300 * math.cos(a), sy + 300 * math.sin(a), stroke(col(FUN["yellow"]), 14))
    oval(cv, sx, sy, 190, 190, fill(col(FUN["yellow"]))); oval(cv, sx - 50, sy - 60, 60, 40, fill(col("#FFFFFF", 70)))
    for (x, y, s) in [(190, 430, 1.0), (860, 560, 0.8), (300, 960, 0.7)]:   # puffy clouds
        for dx, dy, r in [(-60, 10, 46), (0, -14, 62), (64, 8, 48), (0, 22, 50)]:
            oval(cv, x + dx * s, y + dy * s, r * s, r * s, fill(col("#FFFFFF", 235)))
    _confetti(cv, W, 330, 1250, seed=4, n=34)
    hp = skia.Path(); hp.moveTo(0, floor_y - 40); hp.quadTo(W * 0.3, floor_y - 150, W * 0.6, floor_y - 50)
    hp.quadTo(W * 0.85, floor_y + 10, W, floor_y - 100); hp.lineTo(W, H); hp.lineTo(0, H); hp.close()
    cv.drawPath(hp, fill(col(FUN["mint"])))
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y, W, H), fill(col("#27B97A")))
    lin(cv, 0, floor_y, W, floor_y, stroke(col("#1E9C66"), 4))


def bg_dawn(cv, W, H, floor_y=1440, **k):
    """Growth Works payoff: the night lifts to a clear blue morning, a silver sun rising, silver hills."""
    p = fill(col("#000000")); p.setShader(vgrad(0, floor_y, col("#1C2DB8"), col("#7F95EC")))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    oval(cv, W / 2, floor_y - 40, 330, 330, fill(col("#FFFFFF", 70), blur=60))
    oval(cv, W / 2, floor_y - 40, 170, 170, fill(col("#E6E9EE")))
    for i in range(9):
        a = math.pi + i * math.pi / 8
        lin(cv, W / 2 + 205 * math.cos(a), floor_y - 40 + 205 * math.sin(a), W / 2 + 250 * math.cos(a), floor_y - 40 + 250 * math.sin(a), stroke(col("#E6E9EE"), 10))
    from .toon2d_props import moon_swirl
    moon_swirl(cv, 200, 400, 50, col("#E6E9EE", 90), swirl=False)
    hp = skia.Path(); hp.moveTo(0, floor_y - 30); hp.quadTo(W * 0.3, floor_y - 120, W * 0.6, floor_y - 40)
    hp.quadTo(W * 0.85, floor_y + 10, W, floor_y - 80); hp.lineTo(W, H); hp.lineTo(0, H); hp.close()
    cv.drawPath(hp, fill(col("#B9C0CC")))
    cv.drawRect(skia.Rect.MakeLTRB(0, floor_y, W, H), fill(col("#9AA3B2")))
    lin(cv, 0, floor_y, W, floor_y, stroke(col("#7F8899"), 4))


DAY_BGS = ("sky_bright", "sky_play")   # light backgrounds: grey-plate captions, day rim light

BACKGROUNDS = {
    "sky_bright": (bg_sky, None),
    "sky_night": (bg_night_sky, None),
    "sky_dawn": (bg_dawn, None),
    "sky_play": (bg_sky_play, None),
    "navy_play": (bg_navy_play, None),
    "stage_dark": (bg_stage, None),
    "stage_blue": (lambda cv, W, H: bg_stage(cv, W, H, tint="#1C2740"), None),
    "stage_plum": (lambda cv, W, H: bg_stage(cv, W, H, tint="#2C1F33"), None),
    "living_room_evening": (lambda cv, W, H: bg_room(cv, W, H, "evening"), None),
    "living_room_night": (lambda cv, W, H: bg_room(cv, W, H, "night", wall="#C9B6D9"), None),
    "dining_table": (lambda cv, W, H: bg_room(cv, W, H, "evening"), table_fg),
    "kitchen_evening": (lambda cv, W, H: bg_room(cv, W, H, "evening", wall="#F2E3C6", floor="#8A6A50", kind="kitchen"), None),
    "balcony_night": (bg_balcony, bg_balcony_fg),
    "bedroom_night": (lambda cv, W, H: bg_room(cv, W, H, "night", wall="#3D4E8C", floor="#5A4A6A", kind="bedroom"), None),
    "school_gate": (lambda cv, W, H: bg_room(cv, W, H, "day", wall="#F6E7A6", floor="#B9A27A"), None),
}


def record(fn, W, H):
    rec = skia.PictureRecorder(); cv = rec.beginRecording(skia.Rect.MakeWH(W, H)); fn(cv, W, H)
    return rec.finishRecordingAsPicture()


# ------------------------------------------------------------------ speech timing

def mouth_curve(lines, who, t):
    """Openness 0..1 and a 'pulse' for head bobs, from word timings (or line span)."""
    for ln in lines:
        if ln.get("speaker") != who or not (ln["t0"] - 0.02 <= t <= ln["t1"] + 0.02):
            continue
        words = ln.get("words") or [{"w": w, "t0": None, "t1": None} for w in ln.get("text", "").split()]
        if words and words[0]["t0"] is None:  # spread across the line
            n = len(words); span = (ln["t1"] - ln["t0"]) / max(1, n)
            words = [{"w": w["w"], "t0": ln["t0"] + i * span, "t1": ln["t0"] + (i + 0.92) * span} for i, w in enumerate(words)]
        for w in words:
            if w["t0"] <= t <= w["t1"]:
                syl = max(1, round(len(w["w"]) / 2.6))
                ph = (t - w["t0"]) / max(0.05, w["t1"] - w["t0"])
                o = abs(math.sin(ph * syl * math.pi))
                return 0.15 + 0.85 * o ** 0.8, (1 - ph) if ph < 0.4 else 0.0
        return 0.05, 0.0
    return 0.0, 0.0


def speaking_line(lines, who, t):
    for ln in lines:
        if ln.get("speaker") == who and ln["t0"] - 0.1 <= t <= ln["t1"] + 0.25:
            return ln
    return None


# ------------------------------------------------------------------ render

POS = {"left": 300, "right": 780, "center": 540}


def _camera(scene, chars, t, dur, W, H):
    cam = scene.get("camera", "static"); k = smooth(t / max(0.01, dur))
    if cam == "push_in":
        return 1.0 + 0.12 * k, W / 2, H * 0.55
    if cam == "pan":
        return 1.15, W / 2 + lerp(-60, 60, k), H * 0.55
    if cam.startswith("close_"):
        who = cam[6:]
        c = next((c for c in chars if c.who == who), None)
        if c:
            sk = c.skel()
            hy = c.floor + (sk["head_cy"] + 0.9 * c.rig.u) * c.scale
            z = 1.85 + 0.08 * k
            return z, c.x + 0.0, hy
    return 1.0, W / 2, H * 0.55


def _camera_fx(scene, t, z, cx, cy, first):
    """Quality pass: a slow hand-held float on every shot, plus a punch-in on the cut into each scene
    (Parent Project / explainer reels cut on the beat with a quick scale settle)."""
    fl = scene.get("float", 1.0)
    z *= 1 + fl * (0.012 + 0.006 * math.sin(t * 0.7 + 0.3))
    cx += fl * 7 * math.sin(t * 0.47); cy += fl * 5 * math.sin(t * 0.61 + 1.1)
    intro = scene.get("intro", "none" if first else "punch")
    if intro == "punch":
        k = ease_out_cubic(t / 0.42); z *= 1 + 0.09 * (1 - k)
    elif intro == "drop":
        k = ease_out_back(t / 0.5); cy -= 120 * (1 - k)
    return z, cx, cy


DUST = np.random.default_rng(11).uniform(0, 1, (34, 4))


def _dust(cv, t, W, H, day=False):
    """Slow floating specks in the spotlight so the stage never sits perfectly still."""
    for (u, v, sp, sz) in DUST:
        x = (u * W + 18 * math.sin(t * 0.4 + v * 9)) % W
        y = (v * H * 0.75 + 120 - t * (8 + 14 * sp)) % (H * 0.75) + 100
        a = int((40 if day else 70) * (0.5 + 0.5 * math.sin(t * (0.8 + sp) + u * 7)))
        oval(cv, x, y, 1.6 + 2.4 * sz, 1.6 + 2.4 * sz, fill(col("#FFFFFF" if day else "#FFE8C8", a)))


def scene_events(scene, lines, duration):
    """Sound-design cues for one scene, in scene seconds: [{t, kind, x}]. The audio stage
    (engine/audio/sfx.py) turns these into pops, whooshes, steps, clanks, stamps and dings."""
    from . import toon2d_props as P
    ev = [] if scene.get("intro", "punch") == "none" else [(0.0, "whoosh", 540)]
    ev += P.prop_events(scene.get("props"), duration)
    out = [{"t": round(t, 3), "kind": k, "x": round(x)} for t, k, x in ev if 0 <= t < duration]
    return sorted(out, key=lambda e: e["t"])


def render(scene, lines, duration, out_path, assets_dir=None, size=(1080, 1920), stills=None, first=None):
    """Writes out_path (mp4) and out_path + '.events.json' (sound cues). stills=[t, ...] writes PNGs
    next to out_path instead of a video (quick look checks)."""
    W, H = size
    if first is None:
        first = scene.get("_index", 1) == 0
    import json
    if not stills:
        Path(str(out_path) + ".events.json").write_text(json.dumps(scene_events({**scene, **({"intro": "none"} if first and "intro" not in scene else {})}, lines, duration)))
    cast = load_cast(assets_dir)
    bgname = scene.get("bg", "living_room_evening")
    bg_png = Path(assets_dir or ".") / "bg" / f"{bgname}.png"
    bg_img = skia.Image.open(str(bg_png)) if bg_png.exists() else None
    draw_bg, draw_fg = BACKGROUNDS.get(bgname, BACKGROUNDS["living_room_evening"])
    bg_pic = None if bg_img else record(draw_bg, W, H)
    fg_pic = record(draw_fg, W, H) if draw_fg else None
    floor = H * 0.8 + 140 if bgname not in ("balcony_night",) else 1600
    flat = bgname.startswith("stage") or bgname.startswith("sky") or bgname == "navy_play"   # explainer look: small flat characters
    day = bgname in DAY_BGS
    rim = "day" if day else ("cool" if bgname in ("stage_blue", "sky_night", "navy_play") else "warm")
    from . import toon2d_props as P
    P.set_theme(scene.get("theme"))   # per-page prop colours (niche visuals.scene_defaults.theme)
    minimal = scene.get("style") == "minimal" or flat
    if flat:
        floor = 1440
    specs = scene.get("characters", [])
    chars = []
    for i, c in enumerate(specs):
        x = c.get("pos", "center"); x = POS.get(x, x) if isinstance(x, str) else float(x)
        facing = 0.0
        if len(specs) > 1:
            facing = 1.0 if x < W / 2 else -1.0
        ch = Character(c["who"], cast[c["who"]], x, floor + (8 if cast[c["who"]].get("build") == "kid" else 0),
                       c.get("scale", 0.72 if minimal else 1.0), facing)
        ch.outline = not minimal
        ch.lit = scene.get("lit", True)
        ch.rim = rim
        ch.enter = c.get("enter", 0.0 if minimal else None)
        ch.hop = c.get("hop")
        chars.append((ch, c))
    for p in scene.get("props") or []:   # rim colour of workers follows the stage light
        if p.get("type") in ("worker",) and "rim" not in p:
            p["rim"] = rim
    surf = skia.Surface(W, H)
    n = max(1, int(round(duration * FPS)))
    frames = [round(x * FPS) for x in stills] if stills else range(n)
    ff = None if stills else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                           "-pix_fmt", "yuv420p", str(out_path)], stdin=subprocess.PIPE)
    for i in frames:
        t = i / FPS
        cv = surf.getCanvas(); cv.clear(skia.ColorWHITE)
        z, cx, cy = _camera(scene, [c for c, _ in chars], t, duration, W, H)
        z, cx, cy = _camera_fx(scene, t, z, cx, cy, first)
        cx = clamp(cx, W / (2 * z), W - W / (2 * z)); cy = clamp(cy, H / (2 * z), H - H / (2 * z))
        cv.save()
        cv.translate(W / 2, H * 0.5); cv.scale(z, z); cv.translate(-cx, -cy)
        if bg_img:
            cv.drawImageRect(bg_img, skia.Rect.MakeWH(W, H))
        else:
            cv.drawPicture(bg_pic)
        speaker_now = next((ln["speaker"] for ln in lines if ln["t0"] - 0.1 <= t <= ln["t1"] + 0.25), None)
        for ch, c in chars:
            ln = speaking_line(lines, ch.who, t)
            pose = (ln or {}).get("pose") or c.get("pose", "idle")
            expr = (ln or {}).get("expr") or c.get("expr")
            m, pulse = mouth_curve(lines, ch.who, t)
            look = c.get("look") or (speaker_now if speaker_now and speaker_now != ch.who else None)
            tgt = next((o for o, _ in chars if o.who == look), None) if look and look != "camera" else None
            look_dx = 0.0 if tgt is None else (1.0 if tgt.x > ch.x else -1.0)
            ch.draw(cv, t, pose, expr, speaking=ln is not None, mouth_open=m, look_dx=look_dx, talk_pulse=pulse)
        if fg_pic:
            cv.drawPicture(fg_pic)
        if flat:
            _dust(cv, t, W, H, day=day)
        cv.restore()
        if scene.get("props") or scene.get("captions") == "top":
            from . import toon2d_props as P
            P.draw_props(cv, scene.get("props"), t, W, H)
            if scene.get("captions") == "top":
                P.top_captions(cv, lines, t, W, y=scene.get("caption_y", 300),
                               backing=scene.get("caption_backing", day))
        # soft vignette
        vg = fill(col('#000000')); vg.setShader(rgrad(W / 2, H * 0.5, H * 0.75, col("#000000", 0), col("#000000", 30 if day else 70)))
        cv.drawRect(skia.Rect.MakeWH(W, H), vg)
        img = surf.makeImageSnapshot()
        if stills:
            img.save(f"{out_path}.{t:05.2f}.png", skia.kPNG)
        else:
            ff.stdin.write(img.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    if ff:
        ff.stdin.close(); ff.wait()
    return out_path


def character_sheet(out_png, assets_dir=None, size=(1080, 1920)):
    """Every cast member in every pose, for review."""
    W, H = 2400, 1500
    cast = load_cast(assets_dir)
    poses = ["idle", "talking", "happy", "surprised", "thinking", "pointing", "arms_crossed", "shrug"]
    surf = skia.Surface(W, H * len(cast) // 2)
    cv = surf.getCanvas(); cv.clear(col("#F6EFE4"))
    for row, (who, spec) in enumerate(cast.items()):
        for j, pose in enumerate(poses):
            ch = Character(who, spec, 150 + j * 300, (row + 1) * (H // 2) - 60, 0.55, 0)
            ch.snap = True
            ch.draw(cv, 1.0, pose, None, speaking=pose == "talking", mouth_open=0.6 if pose == "talking" else 0)
    surf.makeImageSnapshot().save(str(out_png), skia.kPNG)
    return out_png


if __name__ == "__main__":
    if sys.argv[1:2] == ["sheet"]:
        print(character_sheet(sys.argv[2] if len(sys.argv) > 2 else "cast.png"))
