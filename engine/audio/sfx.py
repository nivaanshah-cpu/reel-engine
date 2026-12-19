"""Procedural SFX (original, synthesised here, no licences): a small sound-design kit that lands on the
visual beats. If the visuals stage wrote work/events.json ([{t, kind, x}] from toon2d props, worker steps,
hammer hits, bone bricks, scene cuts), every cue gets its own sound, panned by x. Otherwise falls back to
the old line-based cues (whoosh after the hook, pop per line, tick on the outro).

Kinds: pop, pop_big, word, whoosh, whoosh_s, swish, step, land, clank, brick, stamp, ding, unlock, riser, scan.
"""
import json
from pathlib import Path
import numpy as np, soundfile as sf

SR = 44100
_rng = np.random.default_rng(1)


def _t(d): return np.arange(int(d * SR)) / SR


def _env(t, a, d): return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)


def _noise(n, smooth=1):
    x = _rng.standard_normal(n)
    return np.convolve(x, np.ones(smooth) / smooth, "same") if smooth > 1 else x


def _bp_noise(n, lo, hi):
    """Band-passed noise via FFT mask (cheap and clean for short sounds)."""
    x = _rng.standard_normal(n); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, n) / 8


def pop(pitch=1.0):
    t = _t(0.14); f = (520 + 900 * np.exp(-t * 38)) * pitch
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(t, 0.002, 0.045) * 0.5


def pop_big():
    return pop(0.8) * 1.1 + np.pad(pop(1.6) * 0.4, (int(0.03 * SR), 0))[:int(0.14 * SR)]


def word():
    t = _t(0.06); return np.sin(2 * np.pi * 1400 * t) * _env(t, 0.001, 0.012) * 0.25 + _bp_noise(len(t), 2000, 6000) * _env(t, 0.001, 0.01) * 0.8


def whoosh(d=0.42, lo=300, hi=3000, g=0.5):
    n = int(d * SR); t = np.arange(n) / SR
    x = np.zeros(n); seg = 512
    for i in range(0, n, seg):          # sweeping band: low -> high -> low
        k = i / n; c = lo + (hi - lo) * np.sin(np.pi * k)
        x[i:i + seg] = _bp_noise(min(seg, n - i) + 0, c * 0.6, c * 1.5)[:min(seg, n - i)]
    x = np.convolve(x, np.ones(24) / 24, "same"); x /= max(1e-6, np.abs(x).max())
    return x * np.sin(np.pi * t / t[-1]) ** 1.5 * g * 1.2


def swish(): return whoosh(0.22, 900, 5000, 0.35)


def step():
    t = _t(0.07); return (np.sin(2 * np.pi * 140 * t) * 0.5 + _bp_noise(len(t), 300, 1500) * 2) * _env(t, 0.001, 0.018) * 0.35


def land():
    t = _t(0.22); f = 90 + 120 * np.exp(-t * 30)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.8 + _bp_noise(len(t), 200, 1200) * 2) * _env(t, 0.002, 0.06) * 0.45


def clank():
    t = _t(0.35); s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) for f, a, dcy in
                         [(1180, .5, 14), (2730, .3, 22), (4120, .2, 30), (620, .25, 10)])
    return (s + _bp_noise(len(t), 2000, 8000) * 3 * np.exp(-t * 80)) * 0.32


def brick():
    t = _t(0.09); return (np.sin(2 * np.pi * 820 * t) * 0.6 + np.sin(2 * np.pi * 1530 * t) * 0.3) * _env(t, 0.001, 0.02) * 0.35


def stamp():
    t = _t(0.4); f = 60 + 140 * np.exp(-t * 25)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(t, 0.001, 0.12)
    return (body * 0.9 + _bp_noise(len(t), 150, 3000) * 4 * np.exp(-t * 35)) * 0.55


def ding():
    t = _t(1.1); out = np.zeros(len(t))
    for i, f in enumerate([1318.5, 1975.5]):       # E6 then B6, a bright two-note chime
        tt = t - i * 0.09; m = tt >= 0
        out[m] += (np.sin(2 * np.pi * f * tt[m] + 1.2 * np.sin(2 * np.pi * f * 3.5 * tt[m]) * np.exp(-tt[m] * 6))) * np.exp(-tt[m] * 4.5)
    return out * 0.18


def unlock():
    t = _t(0.5); out = np.zeros(len(t))
    for i, f in enumerate([1046.5, 1318.5, 1568, 2093]):   # little sparkle arpeggio
        tt = t - i * 0.05; m = tt >= 0; out[m] += np.sin(2 * np.pi * f * tt[m]) * np.exp(-tt[m] * 12)
    return out * 0.14 + np.pad(brick(), (0, len(t) - len(brick())))


def riser(d=1.0):
    t = _t(d); f = 300 * 2 ** (t / d * 1.5)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + _bp_noise(len(t), 1500, 7000) * 1.2) * (t / d) ** 1.6 * np.exp(-np.maximum(0, t - d * 0.9) * 40) * 0.45


def scan():
    t = _t(0.6); return np.sin(2 * np.pi * (900 + 400 * np.sin(2 * np.pi * 6 * t)) * t) * _env(t, 0.05, 0.25) * 0.12


KIT = {"pop": lambda: pop(1.0), "pop_big": pop_big, "word": word, "whoosh": whoosh, "whoosh_s": lambda: whoosh(0.3, 400, 2500, 0.3),
       "swish": swish, "step": step, "land": land, "clank": clank, "brick": brick, "stamp": stamp, "ding": ding,
       "unlock": unlock, "riser": riser, "scan": scan}
GAIN = {"step": 0.55, "brick": 0.7, "word": 0.6, "whoosh": 0.8}


def build(tl, out, events=None):
    n = int((tl["duration"] + 1) * SR); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)

    def put(sig, t, x=540, g=1.0):
        s = int(max(0, t) * SR); e = min(n, s + len(sig))
        if e <= s: return
        pan = min(1, max(0, x / 1080)) * 0.6 + 0.2
        L[s:e] += (sig[:e - s] * g * (1 - pan) * 1.4).astype(np.float32)
        R[s:e] += (sig[:e - s] * g * pan * 1.4).astype(np.float32)

    ev_path = Path(events) if events else Path(out).with_name("events.json")
    if ev_path.exists():
        rng = np.random.default_rng(3)
        for e in json.loads(ev_path.read_text()):
            k = e.get("kind")
            if k not in KIT: continue
            sig = KIT[k]()
            if k in ("pop", "step", "brick", "word"):      # tiny pitch variation so repeats don't sound robotic
                r = rng.uniform(0.92, 1.08); idx = np.arange(0, len(sig) - 1, r); sig = np.interp(idx, np.arange(len(sig)), sig)
            put(np.asarray(sig), e["t"] - (0.04 if k in ("whoosh", "riser") else 0), e.get("x", 540), GAIN.get(k, 1.0))
    else:   # legacy cues for templates that don't emit events
        for l in tl["lines"]:
            if l["key"] == "hook": put(whoosh(), l["t1"] - 0.1)
            elif l["key"] == "outro": put(brick(), l["t0"]); put(brick(), l["t0"] + 0.09)
            else: put(pop(), l["t0"] - 0.08)
    peak = max(1e-6, float(np.abs(np.stack([L, R])).max()))
    if peak > 0.95: L /= peak / 0.95; R /= peak / 0.95
    sf.write(out, np.stack([L, R], 1), SR)
