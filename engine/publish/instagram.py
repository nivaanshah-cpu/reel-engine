"""Publish approved reels to Instagram (runs in GitHub Actions; see .github/workflows/publish.yml).

Approval = merging the episode PR. Episodes on main with status "ready" are approved. The video that gets posted is the exact
file that was reviewed: the GitHub release asset attached to the review (reel-<niche>-<id>).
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


def publish_episode(niche, ep, dry=False):
    uid, tok = niche.secret("IG_USER_ID"), niche.secret("IG_TOKEN")
    if not (uid and tok):
        print(f"{niche.slug}: missing IG_USER_ID_/IG_TOKEN_ secrets, not posting"); return None
    tag = ep["review"]["release_tag"]
    tmp = Path(tempfile.mkdtemp())
    video = _release_asset(tag, "reel.mp4", tmp / "reel.mp4")
    caption = Path(_release_asset(tag, "caption.txt", tmp / "caption.txt")).read_text(encoding="utf-8")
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


def publish_due(niche, episode_id=None, dry=False, only_due=True):
    if not niche.get("publish", True) and not dry:   # page-level switch (niche.yaml publish: false)
        print(f"{niche.slug}: publishing is off (niche.yaml publish: false); not posting"); return
    eps = [e for e in niche.episodes() if e.get("status") == "ready" and e.get("review", {}).get("release_tag")]
    if episode_id: eps = [e for e in eps if e["id"] == episode_id]
    if not eps:
        print(f"{niche.slug}: nothing merged + ready to post"); return
    posts = read_jsonl(niche.data / "posts.jsonl")
    today = dt.datetime.now(IST).date().isoformat()
    if only_due and not episode_id:
        hh, mm = map(int, niche["post_time_ist"].split(":"))
        now = dt.datetime.now(IST)
        if (now.hour, now.minute) < (hh, mm):
            print(f"{niche.slug}: before slot {niche['post_time_ist']} IST"); return
        if any(p["posted_at"][:10] == today for p in posts):
            print(f"{niche.slug}: already posted today"); return
    publish_episode(niche, eps[0], dry=dry)
