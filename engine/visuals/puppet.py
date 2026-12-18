"""Fallback 2D scene renderer (same contract as toon2d): flat-colour room + simple cut-out characters
with mouth flaps, blinks and breathing. Uses PNG art if present:
  assets/bg/<bg>.png, assets/characters/<who>/<pose>.png (+ <pose>_talk.png for the open mouth).
render(scene, lines, duration, out_path, assets_dir, size) -> silent mp4."""
import hashlib, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw

FPS = 30
ROOMS = {"evening": ((255, 196, 140), (120, 86, 120)), "night": ((40, 52, 96), (18, 22, 44)), "day": ((210, 232, 245), (160, 196, 210))}
KIDS = ("kid", "beti", "beta", "son", "daughter", "child", "bachcha", "girl", "boy")


def _col(who, k):
    h = hashlib.md5(f"{who}{k}".encode()).digest(); return tuple(60 + b % 170 for b in h[:3])


def _bg(scene, size, assets):
    W, H = size; p = Path(assets) / "bg" / f"{scene.get('bg', '')}.png"
    if p.exists(): return Image.open(p).convert("RGBA").resize(size)
    top, bot = ROOMS.get(scene.get("time", "evening"), ROOMS["evening"])
    im = Image.new("RGBA", size); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H; d.line((0, y, W, y), fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
    d.rectangle((0, int(H * 0.72), W, H), fill=(90, 62, 48))                       # floor
    d.rectangle((int(W * .62), int(H * .22), int(W * .9), int(H * .42)), fill=(250, 230, 190), outline=(70, 50, 40), width=10)  # window
    return im


def _char(who, talking_open, blink, size_k):
    W, H = 420, 900; im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    skin, shirt, hair = (224, 172, 130), _col(who, "shirt"), (40, 28, 24)
    hy = 180; r = 110
    d.rounded_rectangle((70, 330, 350, 860), 110, fill=shirt)                     # body
    d.ellipse((210 - r, hy - r, 210 + r, hy + r), fill=skin)                        # head
    d.pieslice((210 - r - 6, hy - r - 10, 210 + r + 6, hy + r - 20), 180, 360, fill=hair)
    for ex in (170, 250):                                                           # eyes
        if blink: d.line((ex - 14, hy + 5, ex + 14, hy + 5), fill=(20, 20, 20), width=6)
        else: d.ellipse((ex - 11, hy - 8, ex + 11, hy + 16), fill=(20, 20, 20))
    if talking_open: d.ellipse((188, hy + 45, 232, hy + 80), fill=(120, 30, 40))
    else: d.arc((185, hy + 35, 235, hy + 70), 20, 160, fill=(120, 30, 40), width=6)
    return im.resize((int(W * size_k), int(H * size_k)))


def render(scene, lines, duration, out_path, assets_dir, size=(1080, 1920)):
    W, H = size; bg = _bg(scene, size, assets_dir); chars = scene.get("characters", [])
    pos = {"left": .27, "center": .5, "right": .73}
    n = int(duration * FPS) + 1
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS; im = bg.copy()
        for c in chars:
            who = c["who"]; kid = any(k in who.lower() for k in KIDS)
            speaking = any(l["speaker"] == who and l["t0"] <= t < l["t1"] for l in lines)
            open_m = speaking and int(t * 9 + hash(who) % 3) % 2 == 0
            blink = (t + hash(who) % 5) % 3.7 < 0.12
            png = Path(assets_dir) / "characters" / who / f"{c.get('pose', 'idle')}{'_talk' if open_m else ''}.png"
            spr = Image.open(png).convert("RGBA") if png.exists() else _char(who, open_m, blink, 0.78 if kid else 1.0)
            breathe = 6 * math.sin(t * 2.2 + hash(who) % 7)
            x = int(W * pos.get(c.get("pos", "center"), .5) - spr.width / 2); y = int(H * 0.9 - spr.height + breathe)
            im.alpha_composite(spr, (x, y))
        if scene.get("camera") == "push_in":
            z = 1 + 0.06 * t / max(duration, 0.1); cw, ch = W / z, H / z
            im = im.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize(size)
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    return out_path
