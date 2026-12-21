"""Voice stage: episode -> voice.wav + timeline.json (line + word timings).

Each script line is synthesised separately, so line start/end times are exact. Word times inside a
line are spread by spoken length (good enough for 1-3 word captions, and works for Hindi where
Whisper alignment is unreliable). Captions never depend on the provider. Providers are pluggable:
  kokoro      Apache-2.0, tiny, CPU, fast; robotic Hindi (old default)
  veena       Maya Research Veena, Apache-2.0, free, natural Hindi/Hinglish; CPU-heavy (~10 min/reel)
  elevenlabs  paid API (ELEVENLABS_API_KEY), most polished
  parler      AI4Bharat Indic Parler-TTS, Apache-2.0, gated (HF_TOKEN)
  file        pre-recorded clips at niches/<n>/episodes/<id>/voice/<key>.wav (a human, or any other TTS)
Switch per page in niche.yaml (voice.narrator picks a preset) or per run with REEL_NARRATOR=<preset>.
"""
import importlib, json, os, re
import numpy as np
import soundfile as sf
from .. import templates

SR = 24000
PROVIDERS = {"kokoro": "engine.voice.kokoro", "veena": "engine.voice.veena", "elevenlabs": "engine.voice.elevenlabs",
             "parler": "engine.voice.parler", "file": "engine.voice.file"}

_VOWEL_SIGNS = re.compile(r"[\u093e-\u094c\u0962\u0963]")


def _weight(w):
    # spoken-length proxy: letters, with Devanagari vowel signs counted lighter
    base = len(re.sub(r"[^\w\u0900-\u097f]", "", w))
    return max(1.0, base - 0.5 * len(_VOWEL_SIGNS.findall(w))) + 1.2


def _voiced_clock(audio, hop=0.02, thr_db=-38.0):
    """Cumulative voiced seconds per 20 ms frame, so word slots skip the pauses inside a line
    (natural voices like Veena pause at commas; a straight split drifts by up to ~0.8 s)."""
    n = int(hop * SR)
    fr = audio[: len(audio) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    voiced = db > max(thr_db, db.max() - 32)
    return np.concatenate([[0.0], np.cumsum(voiced) * hop]), hop


def word_times(text, t0, t1, lead=0.06, tail=0.1, audio=None):
    words = text.split()
    if not words: return []
    ws = [_weight(w) for w in words]; tot = sum(ws)
    if audio is not None and len(audio) > SR // 10:
        clock, hop = _voiced_clock(audio)
        total = clock[-1]
        if total > 0.2:
            def at(v):  # voiced seconds -> line time
                return t0 + float(np.searchsorted(clock, v, side="left")) * hop
            out, acc = [], 0.0
            for w, k in zip(words, ws):
                a, b = acc / tot * total, (acc + k) / tot * total; acc += k
                s0 = at(a + 1e-6) - (0.04 if not out else 0.0)
                out.append({"w": w, "t0": round(max(t0, s0), 3), "t1": round(at(b), 3)})
            return out
    span = max(0.1, (t1 - tail) - (t0 + lead))
    out, t = [], t0 + lead
    for w, k in zip(words, ws):
        d = span * k / tot; out.append({"w": w, "t0": round(t, 3), "t1": round(t + d, 3)}); t += d
    return out


def trim(a, thr=0.008):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0: return a
    return a[max(0, idx[0] - 240): idx[-1] + 1200]


def speaker_cfg(vcfg, speaker):
    """niche voice config, overridden by voice.speakers.<speaker> (e.g. mom / kid / narrator)."""
    sp = (vcfg.get("speakers") or {}).get(speaker or "narrator") or {}
    out = {**vcfg, **{k: v for k, v in sp.items() if not isinstance(v, dict)}}
    for k, v in sp.items():
        if isinstance(v, dict): out[k] = {**vcfg.get(k, {}), **v}
    return out


def pitch_up(a, factor):
    """Raise pitch by `factor` keeping duration (synth slower, then resample). Used for kid voices."""
    from scipy.signal import resample_poly
    up, down = 100, int(round(100 * factor))
    return resample_poly(a, up, down).astype(np.float32)


def pitch_shift(a, factor):
    """Change pitch by `factor` (0.74 = deeper) keeping the exact duration, so word timings stay valid.
    Uses FFmpeg's rubberband with formants moved too, which turns a light voice into a deeper, more
    adult-male one (Growth Works narrator: Veena agastya at 0.74, about 213 Hz -> 158 Hz)."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        i, o = os.path.join(d, "i.wav"), os.path.join(d, "o.wav")
        sf.write(i, a, SR)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", i, "-af",
                        f"rubberband=pitch={factor}:formant=shifted:pitchq=quality", "-ar", str(SR), "-ac", "1", o], check=True)
        b, _ = sf.read(o, dtype="float32")
    return b[:len(a)] if len(b) >= len(a) else np.pad(b, (0, len(a) - len(b)))


def _elevenlabs_unavailable():
    """Why the ElevenLabs narrator can't run here (no key / host blocked), or None if it can."""
    if not os.environ.get("ELEVENLABS_API_KEY"):
        return "no ELEVENLABS_API_KEY"
    import urllib.request, urllib.error
    try:
        urllib.request.urlopen("https://api.elevenlabs.io/v1/models", timeout=10)
    except urllib.error.HTTPError:
        return None          # host reachable (401/403 just means this probe sent no key)
    except Exception as e:
        return f"api.elevenlabs.io unreachable: {type(e).__name__}"
    return None


class Voices:
    def __init__(self, vcfg, ep, niche):
        self.ep, self.niche, self.cache = ep, niche, {}
        sp = dict(vcfg.get("speakers") or {})
        # narrator gender/voice switch: voice.narrator = "female" | "male" picks voice.presets.<name>;
        # REEL_NARRATOR=male (env) overrides it for one run, e.g. to render both and listen.
        pick = os.environ.get("REEL_NARRATOR") or vcfg.get("narrator")
        if pick:
            preset = (vcfg.get("presets") or {}).get(pick)
            if preset is None:
                raise SystemExit(f"voice.narrator={pick!r} but no voice.presets.{pick} in niche.yaml")
            sp["narrator"] = {**sp.get("narrator", {}), **preset}
            fb = vcfg.get("fallback")
            if preset.get("provider") == "elevenlabs" and fb and not os.environ.get("REEL_NO_FALLBACK"):
                why = _elevenlabs_unavailable()
                if why:
                    print(f"voice: ElevenLabs not usable here ({why}); using fallback narrator {fb!r}")
                    sp["narrator"] = {**sp.get("narrator", {}), **vcfg["presets"][fb]}
        for who, o in (ep.get("voices") or {}).items():  # per-episode overrides
            sp[who] = {**sp.get(who, {}), **o}
        self.vcfg = {**vcfg, "speakers": sp}

    def say(self, text, key, speaker=None):
        cfg = speaker_cfg(self.vcfg, speaker)
        pitch = float(cfg.get("pitch", 1.0))
        ck = (cfg["provider"], speaker)
        if ck not in self.cache:
            c2 = dict(cfg)
            if pitch != 1.0 and cfg["provider"] == "kokoro":  # slow it down first so pitch-up keeps the pace
                c2["kokoro"] = {**cfg["kokoro"], "speed": cfg["kokoro"].get("speed", 1.0) / pitch}
            self.cache[ck] = importlib.import_module(PROVIDERS[cfg["provider"]]).Provider(c2, self.ep, self.niche)
        prov = self.cache[ck]
        a = prov.say(text, key)
        if pitch != 1.0:
            # kokoro was synthesised slower above, so resampling restores the pace; other providers (Veena)
            # can't change speed, so shift pitch in place and keep the duration
            a = pitch_up(a, pitch) if cfg["provider"] == "kokoro" else pitch_shift(a, pitch)
        return a, prov.name + (f"@{pitch}" if pitch != 1.0 else "")


def build(ep, niche, out_dir):
    vcfg = niche["voice"]
    voices = Voices(vcfg, ep, niche)
    tpl = templates.get(ep["template"])
    script = tpl.voice_script(ep, vcfg["pause_s"])
    parts, t, lines, names = [np.zeros(int(0.15 * SR), np.float32)], 0.15, [], set()
    for item in script:
        a, name = voices.say(item["text"], item["key"], item.get("speaker"))
        a = trim(a.astype(np.float32)); names.add(name)
        t0 = t; parts.append(a); t += len(a) / SR
        lines.append({"key": item["key"], "speaker": item.get("speaker"), "text": item["text"], "t0": round(t0, 3), "t1": round(t, 3),
                      "words": word_times(_display(item["text"]), t0, t, audio=a)})
        parts.append(np.zeros(int(item["pause"] * SR), np.float32)); t += item["pause"]
    audio = np.concatenate(parts)
    sf.write(out_dir / "voice.wav", audio, SR)
    tl = {"duration": round(t, 3), "voice": ", ".join(sorted(names)), "lines": lines}
    json.dump(tl, open(out_dir / "timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return tl


def _display(text):
    # captions show what is said; strip pronunciation hints like [6:30](साढ़े छह)
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


def spoken(text):
    # TTS reads the hint: "[6:30](साढ़े छह)" -> "साढ़े छह"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\2", text)
