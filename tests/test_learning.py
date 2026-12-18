"""Smoke tests for the data side (no network): scout ingest -> plan, posts+insights -> learn."""
import json, tempfile, datetime as dt
from pathlib import Path
from engine.config import Niche
from engine import learn, plan
from engine.scout import ingest


def _niche(tmp):
    n = Niche("umar-ke-hisaab"); n.data = Path(tmp); (n.data / "scout").mkdir(exist_ok=True); return n


def test_learn_and_plan():
    with tempfile.TemporaryDirectory() as tmp:
        n = _niche(tmp)
        for i, (cl, hs, saves) in enumerate([("sleep", "scenario_question", 90), ("sleep", "age_callout", 70),
                                               ("screens", "myth_check", 5), ("nutrition", "scenario_question", 40)]):
            learn.append_jsonl(n.data / "posts.jsonl", {"episode": f"e{i}", "media_id": f"m{i}", "posted_at": "2026-12-01T19:30:00+05:30",
                                                       "features": {"topic_cluster": cl, "hook_style": hs}, "template": "age_chart"})
            learn.append_jsonl(n.data / "insights.jsonl", {"media_id": f"m{i}", "episode": f"e{i}", "day": 3, "reach": 10000,
                                                          "saved": saves, "shares": saves // 2, "comments": 10, "likes": 300})
        out = learn.learn(n)
        f = out["features"]["topic_cluster"]
        assert f["sleep"]["score"] > f["screens"]["score"]
        rep = {"date": dt.date.today().isoformat(), "source": "manual", "items": [
            {"id": "a1", "account": "x", "url": "https://instagram.com/reel/a1", "views": 900000, "account_median_views": 50000,
             "hook_text": "बच्चों को कितना पानी?", "format": "chart", "topic": "nutrition", "audience_signal": "parents"},
            {"id": "a2", "account": "y", "url": "https://instagram.com/reel/a2", "views": 2000000, "account_median_views": 100000,
             "hook_text": "height kaise badhaye", "format": "talking_head", "topic": "height", "audience_signal": "teens"}]}
        p = Path(tmp) / "r.json"; p.write_text(json.dumps(rep, ensure_ascii=False))
        print(ingest.ingest(n, p))
        b = plan.brief(n)
        assert b["scout_top"][0]["url"].endswith("a1") and b["scout_skipped_teen"] == 1
        print(b["text"][:900])


if __name__ == "__main__":
    test_learn_and_plan(); print("ok")
