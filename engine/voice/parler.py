"""AI4Bharat Indic Parler-TTS (Apache-2.0). Optional: needs torch + parler-tts
(pip install torch git+https://github.com/huggingface/parler-tts.git) and a free Hugging Face token
(HF_TOKEN) from an account that accepted the model's terms (the repo is gated). ~0.9B params, CPU-slow
(minutes per reel) but more natural Hindi than Kokoro. Voice chosen by description text."""
import numpy as np
from scipy.signal import resample_poly
from . import spoken

_M = {}


class Provider:
    def __init__(self, cfg, ep, niche):
        import torch
        if not hasattr(torch.jit, "script"):  # newer torch dropped it; descript-audio-codec still decorates with it
            torch.jit.script = lambda f=None, *a, **k: f
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer
        self.c = cfg.get("parler", {}); self.name = "parler:" + self.c.get("speaker", "Divya")
        mid = "ai4bharat/indic-parler-tts"
        if not _M:
            _M["m"] = ParlerTTSForConditionalGeneration.from_pretrained(mid).eval()
            _M["tok"] = AutoTokenizer.from_pretrained(mid)
            _M["dtok"] = AutoTokenizer.from_pretrained(_M["m"].config.text_encoder._name_or_path)
        self.torch = torch
        self.desc = self.c.get("description") or (
            f"{self.c.get('speaker', 'Divya')} speaks in a warm, friendly, conversational tone at a moderately fast pace. "
            "The recording is very clear and close-up with no background noise.")

    def say(self, text, key):
        m, tok, dtok = _M["m"], _M["tok"], _M["dtok"]
        d = dtok(self.desc, return_tensors="pt"); p = tok(spoken(text), return_tensors="pt")
        with self.torch.no_grad():
            self.torch.manual_seed(7)
            out = m.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                             prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
        a = out.cpu().numpy().squeeze().astype(np.float32)
        return resample_poly(a, 24000, m.config.sampling_rate).astype(np.float32)
