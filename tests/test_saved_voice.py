"""Saved voice track: round trip, stale-script guard, and what publish picks up."""
import copy, glob, json, sys
from pathlib import Path
import numpy as np, pytest, soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import ROOT, templates
from engine.config import Niche, load_episode
from engine.publish import instagram as ig
from engine.voice import saved


@pytest.fixture
def reel(tmp_path):
    ep = load_episode(sorted(glob.glob(str(ROOT / "niches/growth-works/episodes/*.json")))[0])
    n = Niche("growth-works"); n.dir = tmp_path / "page"
    work = tmp_path / "build"; work.mkdir()
    audio = (np.random.default_rng(1).normal(0, 3000, 24000)).astype(np.int16)
    sf.write(work / "voice.wav", audio, 24000, subtype="PCM_16")
    script = templates.get(ep["template"]).voice_script(ep, n["voice"]["pause_s"])
    json.dump({"duration": 1.0, "voice": "t", "lines": [{"key": x["key"], "text": x["text"]} for x in script]}, open(work / "timeline.json", "w"))
    return ep, n, work, audio


def test_round_trip_is_lossless(reel, tmp_path):
    ep, n, work, audio = reel
    saved.save(ep, n, work)
    out = tmp_path / "again"; out.mkdir()
    assert saved.restore(ep, n, out)["duration"] == 1.0
    assert (sf.read(out / "voice.wav", dtype="int16")[0] == audio).all()


def test_changed_script_is_refused(reel, tmp_path):
    ep, n, work, _ = reel
    saved.save(ep, n, work)
    ep2 = copy.deepcopy(ep); ep2["scenes"][0]["lines"][0]["text"] += " x"
    with pytest.raises(SystemExit): saved.restore(ep2, n, tmp_path)


def test_missing_voice_is_refused(reel, tmp_path):
    ep, n, _, _ = reel
    with pytest.raises(SystemExit): saved.restore(ep, n, tmp_path)


@pytest.mark.parametrize("review,status,picked,render", [
    ({"voice": "v"}, "ready", True, True), ({"release_tag": "r"}, "ready", True, False),
    ({}, "ready", False, False), ({"voice": "v"}, "draft", False, False)])
def test_what_gets_posted(monkeypatch, review, status, picked, render):
    n = Niche("growth-works"); n.cfg["publish"] = True
    ep = {"id": "e", "status": status, "review": review}
    monkeypatch.setattr(n, "episodes", lambda: [ep]); monkeypatch.setattr(n, "secret", lambda k: "x")
    assert bool(ig.pick_due(n, episode_id="e")) is picked
    assert ig.needs_render(n, episode_id="e") is render


def test_publish_off_never_posts(monkeypatch):
    n = Niche("growth-works"); n.cfg["publish"] = False
    monkeypatch.setattr(ig, "publish_episode", lambda *a, **k: pytest.fail("posted"))
    ig.publish_due(n)
