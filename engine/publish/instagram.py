"""Publish approved reels to Instagram (runs in GitHub Actions; see .github/workflows/publish.yml).

Approval = merging the episode PR. Episodes on main with status "ready" are approved. The video is rendered
here from the episode and the voice track committed with it (review.voice). Older reels that were reviewed as a
GitHub release asset (review.release_tag) still post that file.
Flow: resumable upload (no public URL needed) -> wait for processing -> media_publish -> log.
"""
import datetime as dt, json, os, subprocess, tempfile
from pathlib import Path
import requests
from .. import ROOT, meta_api
from ..config import save_episode
from ..learn import read_jsonl, append_jsonl

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _repo():
    return os.environ.get("GITHUB_REPOSITORY", "nivaanshah-cpu/reel-engine")


def _release_asset(tag, name, dest):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    rel = requests.get(f"https://api.github.com/repos/{_repo()}/releases/tags/{tag}", headers=h, timeout=60)
    rel.raise_for_status()
    a = next(a for a in rel.json()["assets"] if a["name"] == name)
    with requests.get(a["url"], headers={**h, "Accept": "application/octet-stream"}, stream=True, timeout=600) as r:
        r.raise_for_status(); Path(dest).write_bytes(r.content)
    return dest


def _reel_files(ep, tmp):
    """(video path, caption text) for an approved episode."""
    tag = ep["review"].get("release_tag")
    if tag:
        video = _release_asset(tag, "reel.mp4", tmp / "reel.mp4")
        return video, Path(_release_asset(tag, "caption.txt", tmp / "caption.txt")).read_text(encoding="utf-8")
    from ..render import build
    out = build(ep["_path"], saved_voice=True)
    return out / "reel.mp4", (out / "caption.txt").read_text(encoding="utf-8")


def publish_episode(niche, ep, dry=False):
    uid, tok = niche.secret("IG_USER_ID"), niche.secret("IG_TOKEN")
    if not (uid and tok):
        print(f"{niche.slug}: missing IG_USER_ID_/IG_TOKEN_ secrets, not posting"); return None
    video, caption = _reel_files(ep, Path(tempfile.mkdtemp()))
    if dry:
        print(f"[dry-run] would post {ep['id']} ({video.stat().st_size/1e6:.1f} MB)"); return None
    c = requests.post(f"{meta_api.GRAPH}/{uid}/media", headers={"Authorization": f"Bearer {tok}"},
                      json={"media_type": "REELS", "upload_type": "resumable", "caption": caption,
                            "share_to_feed": True, "thumb_offset": int(ep.get("cover_offset_ms", 600))}, timeout=60)
    c.raise_for_status(); cid = c.json()["id"]
    size = video.stat().st_size
    with open(video, "rb") as f:
        u = requests.post(f"{meta_api.RUPLOAD}/{cid}", headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, data=f, timeout=1800)
    u.raise_for_status()
    meta_api.wait_container(cid, tok)
    mid = meta_api.post(f"{uid}/media_publish", tok, creation_id=cid)["id"]
    link = meta_api.get(mid, tok, fields="permalink").get("permalink")
    rec = {"episode": ep["id"], "media_id": mid, "permalink": link, "posted_at": dt.datetime.now(IST).isoformat(),
           "features": ep.get("features", {}), "topic_id": ep.get("topic_id"), "template": ep["template"]}
    append_jsonl(niche.data / "posts.jsonl", rec)
    ep["status"] = "posted"; ep["posted"] = {"media_id": mid, "permalink": link, "at": rec["posted_at"]}
    save_episode(ep)
    print(f"posted {ep['id']} -> {link}")
    return rec


def post_slots(niche):
    """Posting times (IST, "HH:MM"), earliest first: niche post_times_ist list, else the single post_time_ist."""
    return sorted(niche.get("post_times_ist") or [niche["post_time_ist"]])


def pick_due(niche, episode_id=None, dry=False, only_due=True):
    """The approved episode to post now, or None (and says why)."""
    if not niche.get("publish", True) and not dry:   # page-level switch (niche.yaml publish: false)
        print(f"{niche.slug}: publishing is off (niche.yaml publish: false); not posting"); return
    eps = [e for e in niche.episodes() if e.get("status") == "ready" and (e.get("review", {}).get("voice") or e.get("review", {}).get("release_tag"))]
    if episode_id: eps = [e for e in eps if e["id"] == episode_id]
    if not eps:
        print(f"{niche.slug}: nothing merged + ready to post"); return
    posts = read_jsonl(niche.data / "posts.jsonl")
    today = dt.datetime.now(IST).date().isoformat()
    if only_due and not episode_id:
        slots = post_slots(niche)
        now = dt.datetime.now(IST)
        passed = sum((now.hour, now.minute) >= tuple(map(int, s.split(":"))) for s in slots)
        if not passed:
            print(f"{niche.slug}: before first slot {slots[0]} IST"); return
        done = sum(p["posted_at"][:10] == today for p in posts)
        if done >= passed:   # one post per slot that has passed (2 slots = up to 2 reels a day)
            print(f"{niche.slug}: already posted {done} today (slots passed: {passed} of {len(slots)})"); return
    return eps[0]


def needs_render(niche, **kw):
    """True if the episode due now has to be rendered first (the workflow then installs the render tools)."""
    if not (niche.secret("IG_USER_ID") and niche.secret("IG_TOKEN")):
        return False   # publish will stop at the missing secrets, no point rendering
    ep = pick_due(niche, **kw)
    return bool(ep and not ep["review"].get("release_tag"))


def publish_due(niche, **kw):
    ep = pick_due(niche, **kw)
    if ep:
        publish_episode(niche, ep, dry=kw.get("dry", False))
