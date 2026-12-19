"""Visual stage (pluggable): builds one full-length 1080x1920 background video for the reel.

Providers are tried in the order set in niche.yaml (visuals.providers):
  local   clips/images placed in niches/<n>/episodes/<id>/broll/ (stock you picked, AI character
          shots from the character pipeline, screen recordings). Images get a slow Ken Burns move.
  pexels  free stock video search (needs PEXELS_API_KEY) using the episode's visual.queries
  paper   procedural textured board, always available (fallback)
Templates draw text on top, so any provider can be swapped without touching templates.
"""
import importlib, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from ..templates.base import W, H, FPS

PROVIDERS = {"local": "engine.visuals.local", "pexels": "engine.visuals.pexels", "paper": "engine.visuals.paper"}


def cut_points(tl, n):
    """Cut on line starts so shots change with the voice."""
    starts = [l["t0"] for l in tl["lines"]][1:]
    if n <= 1 or not starts: return [0.0, tl["duration"]]
    step = max(1, len(starts) // (n - 1) if n > 1 else 1)
    pts = [0.0] + starts[::step][: n - 1] + [tl["duration"]]
    return sorted(set(round(p, 3) for p in pts))


def assemble(media, tl, out, dim):
    """media: list of paths (video or image). Returns out path."""
    pts = cut_points(tl, len(media))
    pieces, tmp = [], Path(out).parent
    mult = f"colorchannelmixer=rr={1-dim}:gg={1-dim}:bb={1-dim}"
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        src = Path(media[i % len(media)]); dur = b - a; p = tmp / f"bg_{i}.mp4"
        cover = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        if src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            nf = int(dur * FPS) + 2
            zoom = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},zoompan=z='1+0.06*on/{nf}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={nf}:s={W}x{H}:fps={FPS}"
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(src), "-vf", f"{zoom},{mult}", "-t", f"{dur:.3f}", "-r", str(FPS), "-an", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(p)]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src), "-vf", f"{cover},fps={FPS},{mult}", "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(p)]
        subprocess.run(cmd, check=True); pieces.append(p)
    lst = tmp / "bg_list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in pieces))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    return out


def build(ep, niche, tl, work):
    vc = niche["visuals"]; credits = []
    from .. import templates
    tpl = templates.get(ep["template"])
    if hasattr(tpl, "build_background"):  # e.g. story_2d draws its own scenes
        out, credits = tpl.build_background(ep, niche, tl, work)
        json.dump({"provider": "template", "credits": credits}, open(work / "visuals.json", "w"), indent=1)
        return out
    for name in vc["providers"]:
        mod = importlib.import_module(PROVIDERS[name])
        res = mod.fetch(ep, niche, tl, work)
        if res:
            media, credits = res
            out = work / "background.mp4"
            if name == "paper":
                mod.render(tl, out, niche)
            else:
                assemble(media, tl, out, vc.get("dim", 0.45))
            json.dump({"provider": name, "credits": credits}, open(work / "visuals.json", "w"), indent=1)
            return out
    raise RuntimeError("no visual provider succeeded")


class VideoBG:
    """Sequential frame reader for one render chunk (start_frame onwards)."""

    def __init__(self, path, start_frame=0):
        ss = start_frame / FPS
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{ss:.3f}", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.last = Image.new("RGBA", (W, H), (20, 20, 20, 255))

    def __call__(self, t):
        buf = self.p.stdout.read(W * H * 4)
        if len(buf) == W * H * 4:
            self.last = Image.frombuffer("RGBA", (W, H), buf, "raw", "RGBA", 0, 1).copy()
        return self.last.copy()
