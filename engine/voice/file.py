"""Pre-recorded lines: niches/<n>/episodes/<id>/voice/<key>.wav (any sample rate, mono or stereo)."""
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly


class Provider:
    name = "file"

    def __init__(self, cfg, ep, niche):
        self.dir = Path(ep["_path"]).with_suffix("") / "voice"

    def say(self, text, key):
        a, sr = sf.read(self.dir / f"{key}.wav", dtype="float32")
        if a.ndim > 1: a = a.mean(1)
        return resample_poly(a, 24000, sr).astype(np.float32) if sr != 24000 else a
