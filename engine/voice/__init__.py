"""Voice stage: episode -> voice.wav + timeline.json (line + word timings).

Each script line is synthesised separately, so line start/end times are exact. Word times inside a
line are spread by spoken length (good enough for 1-3 word captions, and works for Hindi where
Whisper alignment is unreliable). Providers are pluggable: kokoro (default, Apache-2.0, CPU),
parler (AI4Bharat Indic Parler-TTS, Apache-2.0, heavier, more natural Hindi), file (pre-recorded
clips at niches/<n>/episodes/<id>/voice/<key>.wav, e.g. a human or paid TTS later).
"""
import importlib, json, re
import numpy as np
import soundfile as sf
from .. import templates

SR = 24000
PROVIDERS = {"kokoro": "engine.voice.kokoro", "parler": "engine.voice.parler", "file": "engine.voice.file"}

_VOWEL_SIGNS = re.compile(r"[\u093e-\u094c\u0962\u0963]")


def _weight(w):
    # spoken-length proxy: letters, with Devanagari vowel signs counted lighter
    base = len(re.sub(r"[^\w\u0900-\u097f]", "", w))
    return max(1.0, base - 0.5 * len(_VOWEL_SIGNS.findall(w))) + 1.2


def word_times(text, t0, t1, lead=0.06, tail=0.1):
    words = text.split()
    if not words: return []
    span = max(0.1, (t1 - tail) - (t0 + lead)); ws = [_weight(w) for w in words]; tot = sum(ws)
    out, t = [], t0 + lead
    for w, k in zip(words, ws):
        d = span * k / tot; out.append({"w": w, "t0": round(t, 3), "t1": round(t + d, 3)}); t += d
    return out


def trim(a, thr=0.008):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0: return a
    return a[max(0, idx[0] - 240): idx[-1] + 1200]


def build(ep, niche, out_dir):
    vcfg = niche["voice"]
    prov = importlib.import_module(PROVIDERS[vcfg["provider"]]).Provider(vcfg, ep, niche)
    tpl = templates.get(ep["template"])
    script = tpl.voice_script(ep, vcfg["pause_s"])
    parts, t, lines = [np.zeros(int(0.15 * SR), np.float32)], 0.15, []
    for item in script:
        a = trim(prov.say(item["text"], item["key"]).astype(np.float32))
        t0 = t; parts.append(a); t += len(a) / SR
        lines.append({"key": item["key"], "text": item["text"], "t0": round(t0, 3), "t1": round(t, 3),
                      "words": word_times(_display(item["text"]), t0, t)})
        parts.append(np.zeros(int(item["pause"] * SR), np.float32)); t += item["pause"]
    audio = np.concatenate(parts)
    sf.write(out_dir / "voice.wav", audio, SR)
    tl = {"duration": round(t, 3), "voice": prov.name, "lines": lines}
    json.dump(tl, open(out_dir / "timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return tl


def _display(text):
    # captions show what is said; strip pronunciation hints like [6:30](साढ़े छह)
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


def spoken(text):
    # TTS reads the hint: "[6:30](साढ़े छह)" -> "साढ़े छह"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\2", text)
