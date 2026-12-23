"""Keep a built reel's voice track with its episode, so GitHub can render the video from it.

The cloud session that writes the reels can't upload videos to GitHub, and the TTS model is too heavy (and too
random) to run again there. So `engine review` commits two small files per reel:
  niches/<page>/voice/<episode id>/voice.flac      lossless, about 0.5-1 MB
  niches/<page>/voice/<episode id>/timeline.json   line and word timings
and the preview and publish workflows render the picture around that exact voice take.
"""
import json, shutil
import soundfile as sf
from .. import templates


def folder(ep, niche):
    return niche.dir / "voice" / ep["id"]


def _script(ep, niche):
    tpl = templates.get(ep["template"])
    return [(x["key"], x["text"]) for x in tpl.voice_script(ep, niche["voice"]["pause_s"])]


def save(ep, niche, work):
    """Copy the voice of the last build next to the episode. Returns the folder."""
    d = folder(ep, niche); d.mkdir(parents=True, exist_ok=True)
    audio, sr = sf.read(work / "voice.wav", dtype="int16")
    sf.write(d / "voice.flac", audio, sr, subtype="PCM_16")
    shutil.copyfile(work / "timeline.json", d / "timeline.json")
    restore_check(ep, niche)
    return d


def restore_check(ep, niche):
    """The saved timeline, or an error if it is missing or the script changed after the voice was recorded."""
    d = folder(ep, niche)
    if not (d / "voice.flac").exists() or not (d / "timeline.json").exists():
        raise SystemExit(f"no saved voice for {ep['id']} in {d}")
    tl = json.load(open(d / "timeline.json", encoding="utf-8"))
    if [(l["key"], l["text"]) for l in tl["lines"]] != _script(ep, niche):
        raise SystemExit(f"{ep['id']}: the spoken lines changed after the voice was recorded; build and review it again")
    return tl


def restore(ep, niche, work):
    """Put the saved voice where the renderer expects it. Returns the timeline."""
    tl = restore_check(ep, niche)
    audio, sr = sf.read(folder(ep, niche) / "voice.flac", dtype="int16")
    sf.write(work / "voice.wav", audio, sr, subtype="PCM_16")
    shutil.copyfile(folder(ep, niche) / "timeline.json", work / "timeline.json")
    return tl
