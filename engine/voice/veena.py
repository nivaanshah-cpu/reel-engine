"""Veena TTS by Maya Research (Apache-2.0, ungated on Hugging Face): natural Hindi + English + code-mixed
speech. 3B Llama backbone that writes SNAC 24 kHz audio codes. Runs on CPU (bf16, ~8 GB RAM, roughly
20x slower than real time on 4 vCPU, so ~10 min of voice work per 35 s reel). No API key needed.

Voices: kavya (warm), maitri (clear), agastya (deep, male), vinaya (bright).
Needs: pip install torch transformers snac   (weights download on first use, ~7 GB + 80 MB).

Takes: Veena samples randomly, so a line now and then comes out with a slurred word. With
`takes: N` (default 2) each line is checked by Whisper and re-generated with another seed when the
character error is above `max_cer`; the cleanest take wins. Needs faster-whisper; skipped if missing.
"""
import re, unicodedata
import numpy as np
from . import spoken

_M = {}
SOS, EOS, SOH, EOH, SOA, EOA, OFF = 128257, 128258, 128259, 128260, 128261, 128262, 128266


def _load(model_id, snac_id):
    if "m" in _M:
        return
    import torch
    if not hasattr(torch.jit, "script"):  # newer torch dropped it; snac still decorates with it
        torch.jit.script = lambda f=None, *a, **k: f
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from snac import SNAC
    _M["torch"] = torch
    _M["tok"] = AutoTokenizer.from_pretrained(model_id)
    _M["m"] = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16).eval()
    _M["snac"] = SNAC.from_pretrained(snac_id).eval()


def _decode(codes):
    torch = _M["torch"]
    codes = codes[: len(codes) // 7 * 7]
    lv = [[], [], []]
    for i in range(0, len(codes), 7):
        c = [codes[i + j] - OFF - j * 4096 for j in range(7)]
        lv[0] += [c[0]]; lv[1] += [c[1], c[4]]; lv[2] += [c[2], c[3], c[5], c[6]]
    t = [torch.tensor(x).clamp(0, 4095).unsqueeze(0) for x in lv]
    with torch.no_grad():
        return _M["snac"].decode(t).squeeze().float().numpy().astype(np.float32)


def _norm(s):
    s = unicodedata.normalize("NFC", s).replace("\u0901", "\u0902")
    return re.sub(r"[^\u0900-\u0963\u0966-\u097fa-z0-9]", "", s.lower())


def cer(ref, hyp):
    a, b = _norm(ref), _norm(hyp)
    if not a:
        return 0.0
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1] / len(a)


_W = {}


def _whisper(size):
    if size not in _W:
        try:
            from faster_whisper import WhisperModel
            _W[size] = WhisperModel(size, device="cpu", compute_type="int8")
        except Exception as e:  # noqa: BLE001 - retakes are optional
            print(f"veena: Whisper check off ({e.__class__.__name__}); using first takes")
            _W[size] = None
    return _W[size]


class Provider:
    def __init__(self, cfg, ep, niche):
        self.c = cfg.get("veena", {})
        self.speaker = self.c.get("speaker", "kavya")
        self.name = f"veena:{self.speaker}"
        _load(self.c.get("model", "maya-research/Veena"), self.c.get("snac", "hubertsiuzdak/snac_24khz"))
        _M["torch"].set_num_threads(int(self.c.get("threads", 0)) or _M["torch"].get_num_threads())

    def _one(self, text, seed):
        torch, tok, m = _M["torch"], _M["tok"], _M["m"]
        ids = tok.encode(f"<spk_{self.speaker}> {text}", add_special_tokens=False)
        inp = [SOH, *ids, EOH, SOA, SOS]
        torch.manual_seed(seed)
        with torch.no_grad():
            out = m.generate(torch.tensor([inp]), max_new_tokens=min(int(len(text) * 1.3) * 7 + 21, 1400),
                             do_sample=True, temperature=float(self.c.get("temperature", 0.4)),
                             top_p=float(self.c.get("top_p", 0.9)), repetition_penalty=1.05,
                             eos_token_id=[EOS, EOA], pad_token_id=tok.pad_token_id or EOA)
        codes = [x for x in out[0][len(inp):].tolist() if OFF <= x < OFF + 7 * 4096]
        if len(codes) < 7:
            raise RuntimeError(f"veena produced no audio for: {text[:40]}")
        return _decode(codes)

    def say(self, text, key):
        text = spoken(text)
        seed0, takes = int(self.c.get("seed", 7)), int(self.c.get("takes", 2))
        w = _whisper(self.c.get("check_model", "small")) if takes > 1 else None
        best = None
        for k in range(max(1, takes)):
            a = self._one(text, seed0 + 101 * k)
            if w is None:
                return a
            from scipy.signal import resample_poly
            segs, _ = w.transcribe(resample_poly(a, 2, 3).astype(np.float32), language=self.c.get("lang", "hi"), beam_size=1)
            e = cer(text, " ".join(s.text for s in segs))
            if best is None or e < best[0]:
                best = (e, a)
            if e <= float(self.c.get("max_cer", 0.3)):
                break
        if k:
            print(f"veena: {key} took {k + 1} takes (best CER {best[0]:.2f})")
        return best[1]
