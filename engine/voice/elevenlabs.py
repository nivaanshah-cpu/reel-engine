"""ElevenLabs (paid). Needs ELEVENLABS_API_KEY (Starter plan or above for commercial use) and network
access to api.elevenlabs.io (add it to the cloud environment's allowlist).

Voice ids from the public Hindi voice library: Monika Sogam (female) 1qEiC6qsybMkmnNdVMbK,
Raju (male) zT03pEAEi0VHKciJODfn. Any voice id from your ElevenLabs account works.
Cost: one reel is ~400 characters, so Starter (75k characters a month) covers 2-3 pages.
"""
import json, os, urllib.request
import numpy as np
from . import spoken

API = "https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=pcm_24000"


class Provider:
    def __init__(self, cfg, ep, niche):
        self.c = cfg.get("elevenlabs", {})
        self.key = os.environ.get("ELEVENLABS_API_KEY")
        if not self.key:
            raise SystemExit("voice provider elevenlabs needs ELEVENLABS_API_KEY")
        self.vid = self.c.get("voice_id", "1qEiC6qsybMkmnNdVMbK")
        self.name = f"elevenlabs:{self.c.get('label', self.vid)}"

    def say(self, text, key):
        body = {"text": spoken(text), "model_id": self.c.get("model", "eleven_multilingual_v2"),
                "voice_settings": {"stability": self.c.get("stability", 0.45), "similarity_boost": 0.8,
                                   "style": self.c.get("style", 0.3), "speed": self.c.get("speed", 1.05)}}
        req = urllib.request.Request(API.format(vid=self.vid), data=json.dumps(body).encode(), method="POST",
                                     headers={"xi-api-key": self.key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            pcm = r.read()
        return (np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0)
