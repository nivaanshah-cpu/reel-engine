"""Procedural sfx: whoosh when the chart arrives, soft pop on each row/beat, tick on the save button."""
import numpy as np, soundfile as sf

SR = 44100


def build(tl, out):
    rng = np.random.default_rng(1)
    n = int((tl["duration"] + 1) * SR); o = np.zeros(n, np.float32)
    def put(sig, t):
        s = int(max(0, t) * SR); e = min(n, s + len(sig)); o[s:e] += sig[:e - s]
    tp = np.arange(int(.12 * SR)) / SR
    pop = (np.sin(2 * np.pi * (900 - 2500 * tp) * tp) * np.exp(-tp * 40) * .22).astype(np.float32)
    ts = np.arange(int(.45 * SR)) / SR
    sw = np.convolve(rng.standard_normal(len(ts)), np.ones(14) / 14, "same") * np.sin(np.pi * ts / ts[-1]) ** 2 * .16
    tk = np.arange(int(.05 * SR)) / SR
    tick = (np.sin(2 * np.pi * 2200 * tk) * np.exp(-tk * 120) * .2).astype(np.float32)
    for l in tl["lines"]:
        if l["key"] == "hook": put(sw.astype(np.float32), l["t1"] - 0.1)
        elif l["key"] == "outro": put(tick, l["t0"]); put(tick, l["t0"] + 0.09)
        else: put(pop, l["t0"] - 0.08)
    sf.write(out, np.stack([o, o], 1), SR)
