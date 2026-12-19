from pathlib import Path

EXT = {".mp4", ".mov", ".webm", ".jpg", ".jpeg", ".png", ".webp"}


def fetch(ep, niche, tl, work):
    d = Path(ep["_path"]).with_suffix("") / "broll"
    media = sorted(p for p in d.glob("*") if p.suffix.lower() in EXT) if d.exists() else []
    if not media: return None
    credits = []
    cf = d / "CREDITS.txt"
    if cf.exists(): credits = [l for l in cf.read_text().splitlines() if l.strip()]
    return [str(m) for m in media], credits
