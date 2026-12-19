from kokoro_onnx import Kokoro
from .. import VENDOR
from . import spoken

_K = None


class Provider:
    def __init__(self, cfg, ep, niche):
        global _K
        self.c = cfg["kokoro"]; self.name = f"kokoro:{self.c['voice']}"
        if _K is None:
            _K = Kokoro(str(VENDOR / "kokoro-v1.0.onnx"), str(VENDOR / "voices-v1.0.bin"))
        self.k = _K

    def say(self, text, key):
        a, sr = self.k.create(spoken(text), voice=self.c["voice"], speed=self.c.get("speed", 1.0), lang=self.c.get("lang", "hi"))
        assert sr == 24000
        return a
