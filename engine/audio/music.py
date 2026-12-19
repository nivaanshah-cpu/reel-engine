"""Procedural music bed (original, no licence issues): EP chords, sub bass, soft drums, hiss. Seeded per episode so pages do not all share one loop."""
import sys, numpy as np, soundfile as sf
SR = 44100
rng = np.random.default_rng(6)
PROGRESSIONS = [
    ([[53, 57, 60, 64, 67], [52, 55, 59, 62, 65], [50, 53, 57, 60, 64], [48, 52, 55, 59, 62]], [41, 40, 38, 36]),
    ([[48, 52, 55, 59, 62], [45, 48, 52, 55, 59], [53, 57, 60, 64, 67], [55, 59, 62, 65, 69]], [36, 33, 41, 43]),
    ([[50, 53, 57, 60, 64], [55, 59, 62, 65, 69], [48, 52, 55, 59, 62], [45, 48, 52, 55, 60]], [38, 43, 36, 33]),
]

def midi(n): return 440 * 2 ** ((n - 69) / 12)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)

def ep_note(f, dur, vel=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    w = sum(amp * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.2 + h * 0.9)) for h, amp in [(1, 1), (2, .35), (3, .12), (4, .05)])
    w *= 1 + 0.18 * np.sin(2 * np.pi * 4.2 * t)  # tremolo
    return (w * env(n, 0.012, 2.4) * vel).astype(np.float32)

def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter fallback
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x).astype(np.float32)

def build(dur, bpm, out, seed=0):
    global rng
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; n = int((dur + 2 + 3 * bar) * SR)
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    # Fmaj9 - Em7 - Dm9 - Cmaj7(add9)  (warm, unresolved, evening)
    chords, bass = PROGRESSIONS[seed % len(PROGRESSIONS)]
    t = 0.0; i = 0
    while t < dur + 1:
        c = chords[i % 4]
        for j, m in enumerate(c):
            s = int((t + j * 0.018) * SR); note = ep_note(midi(m), bar + 0.5, 0.11)
            e = min(n, s + len(note)); pan = 0.35 + 0.3 * (j / 4)
            L[s:e] += note[:e - s] * (1 - pan); R[s:e] += note[:e - s] * pan
        # off-beat melody pluck
        for k, off in enumerate([1.5, 2.5, 3.5]):
            m = c[(i + k * 2) % 5] + 12
            s = int((t + off * beat) * SR); note = ep_note(midi(m), 1.2, 0.05)
            e = min(n, s + len(note)); L[s:e] += note[:e - s] * .6; R[s:e] += note[:e - s] * .4
        # sub bass
        bn = int(bar * SR); tt = np.arange(bn) / SR
        b = (np.sin(2 * np.pi * midi(bass[i % 4]) * tt) * env(bn, 0.02, 1.6) * 0.16).astype(np.float32)
        s = int(t * SR); e = min(n, s + bn); L[s:e] += b[:e - s]; R[s:e] += b[:e - s]
        # drums: soft kick on 1 & 3(and), hat on 8ths w/ swing
        for kb in [0, 2.5]:
            kn = int(0.35 * SR); tk = np.arange(kn) / SR
            kick = np.sin(2 * np.pi * (48 + 60 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9) * 0.22
            s = int((t + kb * beat) * SR); e = min(n, s + kn); L[s:e] += kick[:e - s]; R[s:e] += kick[:e - s]
        for h in range(8):
            hn = int(0.06 * SR); hat = rng.standard_normal(hn) * np.exp(-np.arange(hn) / SR * 70) * (0.02 if h % 2 else 0.032)
            hat = np.diff(hat, prepend=0)  # crude highpass
            s = int((t + (h * 0.5 + (0.08 if h % 2 else 0)) * beat) * SR); e = min(n, s + hn)
            L[s:e] += hat[:e - s] * .8; R[s:e] += hat[:e - s]
        t += bar; i += 1
    hiss = lowpass(rng.standard_normal(n).astype(np.float32), 5000) * 0.006
    crackle = (rng.random(n) > 0.9993) * rng.standard_normal(n) * 0.05
    L += hiss + crackle; R += hiss + crackle
    L, R = lowpass(L, 3800), lowpass(R, 3800)
    st = np.stack([L, R], 1)[: int(dur * SR)]
    fade = np.ones(len(st)); fi = int(0.4 * SR); fo = int(2.0 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    st *= fade[:, None]; st /= np.abs(st).max() / 0.9
    sf.write(out, st, SR)




# ------------------------------------------------------------------ "playful" style (quality pass)
# Bright, bouncy kids-explainer bed: major-key I-V-vi-IV, marimba plucks, pizzicato bass, claps on 2 & 4,
# shaker 16ths and a glock sparkle every 2 bars. Pick it with niche music: {style: playful}.

PLAYFUL = [  # (chord tones, bass root) per bar, C major-ish, transposed by seed
    ([60, 64, 67], 36), ([59, 62, 67], 43), ([57, 60, 64], 45), ([57, 60, 65], 41),
]
MELODY = [[0, 2, 1, 2, 0, 1, 2, 1], [2, 1, 0, 1, 2, 2, 1, 0], [0, 1, 2, 2, 1, 0, 1, 2], [1, 2, 1, 0, 2, 1, 0, 0]]


def marimba(f, dur=0.5, vel=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 26) \
        + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)
    return (w * np.minimum(t / 0.002, 1) * vel).astype(np.float32)


def pluck_bass(f, dur, vel=0.28):
    n = int(dur * SR); t = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 12)
    return (w * np.minimum(t / 0.004, 1) * np.exp(-t * 5) * vel).astype(np.float32)


def clap(rng):
    n = int(0.18 * SR); t = np.arange(n) / SR; x = rng.standard_normal(n)
    from scipy.signal import butter, lfilter
    b, a = butter(2, [900 / (SR / 2), 4000 / (SR / 2)], "band"); x = lfilter(b, a, x)
    e = sum(np.exp(-np.maximum(0, t - d) * 90) * (t >= d) for d in (0, 0.011, 0.023)) + np.exp(-t * 22) * 0.5
    return (x * e * 0.18).astype(np.float32)


def build_playful(dur, bpm, out, seed=0):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; n = int((dur + 2 + 3 * bar) * SR)
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    tr = [0, 2, 5, -3][seed % 4]

    def add(sig, t, pan=0.5, g=1.0):
        s = int(t * SR); e = min(n, s + len(sig))
        if e > s: L[s:e] += sig[:e - s] * g * (1 - pan) * 2; R[s:e] += sig[:e - s] * g * pan * 2

    t = 0.0; i = 0
    while t < dur + 1:
        tones, root = PLAYFUL[i % 4]; tones = [m + tr for m in tones]; root += tr
        for k in range(8):   # marimba 8ths, swung a touch
            sw = 0.06 * beat if k % 2 else 0
            if rng.random() < (0.92 if k % 2 == 0 else 0.6):
                m = tones[MELODY[(i + seed) % 4][k]] + 12
                add(marimba(midi(m), 0.6, 0.16 if k % 2 == 0 else 0.1), t + k * beat / 2 + sw, 0.35 + 0.3 * rng.random())
        for k, m in enumerate(tones):   # soft chord stab on 1
            add(marimba(midi(m), 1.2, 0.07), t + k * 0.012, 0.3 + 0.2 * k)
        for b_, mm in [(0, root), (1.5, root + 7), (2, root + 12), (3, root + 7)]:   # bouncy bass
            add(pluck_bass(midi(mm), beat * 0.9), t + b_ * beat, 0.5)
        for kb in (0, 2):   # kick
            kn = int(0.3 * SR); tk = np.arange(kn) / SR
            add((np.sin(2 * np.pi * (50 + 70 * np.exp(-tk * 35)) * tk) * np.exp(-tk * 10) * 0.25).astype(np.float32), t + kb * beat)
        for kb in (1, 3): add(clap(rng), t + kb * beat, 0.55)
        for h in range(16):   # shaker
            hn = int(0.05 * SR); x = np.diff(rng.standard_normal(hn + 1)) * np.exp(-np.arange(hn) / SR * 60)
            add((x * (0.018 if h % 2 else 0.03)).astype(np.float32), t + h * beat / 4 + (0.02 if h % 2 else 0), 0.7)
        if i % 2 == 1:   # glock sparkle
            for k, m in enumerate(sorted(tones)[::-1]):
                add(marimba(midi(m + 24), 0.8, 0.05), t + 3.5 * beat + k * beat / 6, 0.8)
        t += bar; i += 1
    from scipy.signal import lfilter
    st = np.stack([L, R], 1)[: int(dur * SR)]
    fade = np.ones(len(st)); fi = int(0.15 * SR); fo = int(1.5 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    st *= fade[:, None]; st /= np.abs(st).max() / 0.9
    sf.write(out, st, SR)


_build_lofi = build


def build(dur, bpm, out, seed=0, style="lofi"):
    if style == "playful":
        return build_playful(dur, bpm, out, seed)
    return _build_lofi(dur, bpm, out, seed)
