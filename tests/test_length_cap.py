"""Every reel must be under 40 s (hard rule, all pages)."""
import copy, json
from engine import HARD_MAX_S, ROOT
from engine.check import check
from engine.config import Niche

EP = ROOT / "niches/kids-body-club/episodes/2026-12-22-calcium-builder-vitamin-d-delivery.json"


def _ep():
    ep = json.load(open(EP, encoding="utf-8")); ep["id"] = "test-length-cap"; ep["_path"] = str(EP); return ep


def test_sample_is_under_cap():
    errors, _ = check(_ep(), Niche("kids-body-club"))
    assert not [e for e in errors if "under 40" in e or "too long" in e], errors


def test_long_script_fails():
    ep = _ep(); line = ep["scenes"][1]["lines"][0]
    ep["scenes"][1]["lines"] = [copy.deepcopy(line) for _ in range(6)]
    errors, _ = check(ep, Niche("kids-body-club"))
    assert any(f"under {HARD_MAX_S:.0f}s" in e for e in errors), errors


def test_niche_max_below_cap():
    from engine.config import all_niches
    for n in all_niches(enabled_only=False):
        assert n["max_duration_s"] < HARD_MAX_S, n.slug
