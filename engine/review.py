"""Send a built reel for human approval.

1. Uploads reel.mp4 / cover.jpg / caption.txt to a GitHub pre-release `reel-<niche>-<id>` (private repo,
   so only you can see it). The exact file you watch is the file that gets posted.
2. Marks the episode status "ready" + review info, on a branch `reel/<niche>/<id>`, and opens a PR.
   Merge the PR = approve. Close it = reject (say why in a comment: the next run reads it).
Uses the gh CLI (REST only).
"""
import json, os, subprocess
from pathlib import Path
from . import ROOT
from .config import load_episode, save_episode, Niche


def gh(*args, input=None):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, input=input)
    if r.returncode != 0: raise RuntimeError(f"gh api {' '.join(args[:3])}: {r.stderr[:400]}")
    return json.loads(r.stdout) if r.stdout.strip() else {}


def repo():
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return os.environ.get("GITHUB_REPOSITORY") or "/".join(url.rstrip("/").removesuffix(".git").split("/")[-2:])


def upload_release(ep, out_dir, target):
    tag = f"reel-{ep['niche']}-{ep['id']}"; R = repo()
    try:
        rel = gh(f"repos/{R}/releases/tags/{tag}")
    except RuntimeError:
        rel = gh(f"repos/{R}/releases", "-f", f"tag_name={tag}", "-f", f"target_commitish={target}", "-f", f"name=Reel for review: {ep['id']}",
                 "-F", "prerelease=true", "-f", f"body=Review copy for {ep['niche']}. Merging the PR approves this exact file.")
    for a in rel.get("assets", []):
        gh(f"repos/{R}/releases/assets/{a['id']}", "-X", "DELETE")
    for name, ctype in (("reel.mp4", "video/mp4"), ("cover.jpg", "image/jpeg"), ("caption.txt", "text/plain")):
        f = Path(out_dir) / name
        url = f"https://uploads.github.com/repos/{R}/releases/{rel['id']}/assets?name={name}"
        subprocess.run(["gh", "api", "-X", "POST", url, "-H", f"Content-Type: {ctype}", "--input", str(f)], check=True, capture_output=True)
    return tag, rel["html_url"]


def send(ep_path, base="main"):
    ep = load_episode(ep_path); niche = Niche(ep["niche"])
    out = ROOT / "output" / niche.slug / ep["id"]
    if not (out / "reel.mp4").exists(): raise SystemExit("build it first: python -m engine build " + ep_path)
    branch = f"reel/{niche.slug}/{ep['id']}"
    sh = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
    sh("git", "checkout", "-B", branch)
    tag, url = upload_release(ep, out, base)
    ep["status"] = "ready"; ep["review"] = {"release_tag": tag, "release_url": url}
    save_episode(ep)
    sh("git", "add", "-A", ep_path, str(niche.data), "inbox")
    sh("git", "commit", "-m", f"reel({niche.slug}): {ep['id']} for approval")
    sh("git", "push", "-u", "origin", branch)
    meta = json.load(open(out / "meta.json"))
    body = "\n".join([
        f"**{niche['name']}** · {ep['id']} · {meta['duration']:.0f}s · voice {meta['voice']} · visuals {meta['visuals']['provider']}",
        "", f"▶️ Watch: {url} (reel.mp4)", "",
        "**Merge = approve.** It posts at the page's next free slot (" + ", ".join(niche.get("post_times_ist") or [niche["post_time_ist"]]) + " IST). Close = reject; comment why so the next run learns.",
        "", "### Hook", ep["hook"].get("voice", ""), "", "### Facts",
        *[f"- {f['claim']} — [{f['source']}]({f['url']})" for f in ep.get("facts", [])],
        "", "### Why this topic", ep.get("source_signal", {}).get("reason", ""),
        "", "### Caption", "```", (out / "caption.txt").read_text(encoding="utf-8"), "```"])
    R = repo()
    pr = gh(f"repos/{R}/pulls", "-f", f"title=Reel: {niche['name']} · {ep['id']}", "-f", f"head={branch}", "-f", f"base={base}", "-f", f"body={body}")
    print(pr.get("html_url"))
    return pr
