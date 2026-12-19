"""Fallback background: dark textured board with slow light drift (no stock needed)."""
import subprocess
import numpy as np
from PIL import Image, ImageFilter
from ..templates.base import W, H, FPS, hexrgb


def fetch(ep, niche, tl, work):
    return [], []


def render(tl, out, niche):
    rng = np.random.default_rng(3)
    base = np.array(hexrgb(niche["brand"]["palette"].get("board", "#1E2B2A")), np.float32)
    small = rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32)
    blot = np.array(Image.fromarray(((small - small.min()) / np.ptp(small) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30)), np.float32) / 255
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    tex = base[None, None, :] * (0.85 + 0.25 * blot[..., None]) + 6 * fine[..., None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    n = int(tl["duration"] * FPS) + 1
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        cx, cy = W * (0.3 + 0.4 * np.sin(t * 0.15)), H * (0.35 + 0.1 * np.cos(t * 0.11))
        light = 1 + 0.22 * np.exp(-(((xx - cx) / 700) ** 2 + ((yy - cy) / 900) ** 2))
        if i % 3 == 0:
            fr = np.clip(tex * light[..., None], 0, 255).astype(np.uint8)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
