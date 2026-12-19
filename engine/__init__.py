"""Reel Engine: one codebase, many Instagram pages ("niche packs")."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"
BUILD = ROOT / "build"
DATA = ROOT / "data"
NICHES = ROOT / "niches"

# Hard cap on reel length for every page and template (Nivaan, 2026-12-19: "each reel should be less than 40s max").
# A niche can ask for shorter via max_duration_s, never longer. Enforced by `engine check` and by `engine build`.
HARD_MAX_S = 40.0
