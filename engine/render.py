"""Build one reel: voice -> visuals -> music/sfx -> frames (parallel) -> mix -> package.

Outputs to output/<niche>/<episode id>/: reel.mp4, cover.jpg, caption.txt, meta.json
"""
import hashlib, json, math, multiprocessing as mp, os, shutil, subprocess, time
from pathlib import Path
from . import HARD_MAX_S
from . import BUILD, ROOT, templates, voice, visuals
from .voice import saved  # noqa: F401 - used as voice.saved
from .audio import music, sfx
from .templates.base import W, H, FPS
from .config import Niche, load_episode


# Voice polish (TTS sounds thin and boxy): cut rumble and mud, lift presence and air, tame "s", even out
# levels, and add a very short room so the narrator doesn't sit "outside" the music.
VOICE_CHAIN = ("highpass=f=80,equalizer=f=280:t=q:w=1.1:g=-2.5,equalizer=f=3200:t=q:w=1.2:g=3,"
               "equalizer=f=10000:t=h:w=4000:g=2.5,deesser=i=0.35,"
               "acompressor=threshold=0.08:ratio=3:attack=6:release=90:makeup=2,"
               "aecho=0.9:0.6:28|47:0.08|0.05")


def _chunk(args):
    ep_path, slug, tl, bg_path, a, b, out = args
    ep, niche = load_episode(ep_path), Niche(slug)
    r = templates.get(ep["template"]).Renderer(ep, niche, tl, visuals.VideoBG(bg_path, a))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    for i in range(a, b):
        ff.stdin.write(r.frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    return out


def build(ep_path, workers=None, stills_only=False, saved_voice=False):
    """saved_voice=True renders from the voice track committed with the episode (engine/voice/saved.py): no TTS
    model needed, and the reel gets the exact voice take that was reviewed."""
    ep = load_episode(ep_path); niche = Niche(ep["niche"])
    work = BUILD / niche.slug / ep["id"]; work.mkdir(parents=True, exist_ok=True)
    out = ROOT / "output" / niche.slug / ep["id"]; out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    import os, json as _json
    if saved_voice:
        tl = voice.saved.restore(ep, niche, work)
    elif os.environ.get("REEL_REUSE_VOICE") and (work / "timeline.json").exists() and (work / "voice.wav").exists():
        # visuals-only re-render (lines unchanged): skip the slow TTS and reuse the last voice track
        tl = _json.load(open(work / "timeline.json", encoding="utf-8"))
    else:
        tl = voice.build(ep, niche, work)
    print(f"voice {tl['duration']:.1f}s ({time.time()-t0:.0f}s)")
    if tl["duration"] >= HARD_MAX_S:   # hard rule for every page: stop before spending minutes on frames
        raise SystemExit(f"voice track is {tl['duration']:.1f}s; every reel must be under {HARD_MAX_S:.0f}s. "
                         "Cut lines or a scene and re-run (python -m engine check shows the length too).")
    bg = visuals.build(ep, niche, tl, work); print(f"visuals ({time.time()-t0:.0f}s)")
    tpl = templates.get(ep["template"])
    seed = int(hashlib.md5(ep["id"].encode()).hexdigest(), 16) % 1000
    r = tpl.Renderer(ep, niche, tl, visuals.VideoBG(bg, int(0.6 * FPS)))
    r.cover().save(out / "cover.jpg", quality=92)
    if stills_only:
        for k, tt in enumerate([0.8, r.hook_end + 0.6] + [l["t1"] - 0.3 for l in tl["lines"][1:]]):
            rr = tpl.Renderer(ep, niche, tl, visuals.VideoBG(bg, int(tt * FPS)))
            rr.frame(tt).save(work / f"still_{k:02d}.jpg", quality=88)
        print("stills in", work); return out
    music.build(tl["duration"], niche["music"]["bpm"], str(work / "music.wav"), seed=seed, style=niche["music"].get("style", "lofi"))
    sfx.build(tl, str(work / "sfx.wav"))
    nf = math.ceil(tl["duration"] * FPS); n = workers or max(1, os.cpu_count() or 1)
    c = math.ceil(nf / n)
    jobs = [(ep["_path"], niche.slug, tl, str(bg), i * c, min(nf, (i + 1) * c), str(work / f"part{i}.mp4")) for i in range(n) if i * c < nf]
    with mp.get_context("fork").Pool(len(jobs)) as pool:
        parts = pool.map(_chunk, jobs)
    print(f"frames ({time.time()-t0:.0f}s)")
    (work / "parts.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "parts.txt"), "-c", "copy", str(work / "video.mp4")], check=True)
    g = niche["music"]["gain"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "video.mp4"), "-i", str(work / "voice.wav"), "-i", str(work / "music.wav"), "-i", str(work / "sfx.wav"),
                    "-filter_complex",
                    f"[1:a]aresample=44100,{VOICE_CHAIN if niche['music'].get('voice_polish', True) else 'anull'},aformat=channel_layouts=stereo,asplit[v1][v2];[2:a]volume={g}[m];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];"
                    "[v1][md][3:a]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out / "reel.mp4")], check=True)
    package(ep, niche, tl, work, out)
    print(f"done {out/'reel.mp4'} ({time.time()-t0:.0f}s)")
    return out


def package(ep, niche, tl, work, out):
    cap = ep["caption"]
    text = cap["text"].rstrip()
    vis = json.load(open(work / "visuals.json"))
    credits = [c for c in vis["credits"] if not c.startswith("2D scenes:")]   # stock footage credits only, not our own renderer
    if credits:
        text += "\n\n" + "\n".join(credits[:3])
    srcs = [f"{f['source']}" for f in ep.get("facts", [])]
    if srcs and "source" not in text.lower():   # the writer usually lists sources in the caption already
        text += "\n\nSource: " + "; ".join(dict.fromkeys(srcs))
    text += "\n\n" + " ".join(cap.get("hashtags", []))
    (out / "caption.txt").write_text(text, encoding="utf-8")
    meta = {"id": ep["id"], "niche": niche.slug, "template": ep["template"], "duration": tl["duration"],
            "voice": tl["voice"], "visuals": vis, "features": ep.get("features", {}), "topic_id": ep.get("topic_id"),
            "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    json.dump(meta, open(out / "meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
