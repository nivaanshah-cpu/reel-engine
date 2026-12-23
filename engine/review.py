"""Send a built reel for human approval.

1. Saves the reel's voice track next to the episode (engine/voice/saved.py). No video is uploaded: GitHub renders it
   from the episode + that voice, once as a preview on the PR and once when it is posted.
2. Marks the episode status "ready" + review info, on a branch `reel/<niche>/<id>`, and opens a PR.
   Merge the PR = approve. Close it = reject (say why in a comment: the next run reads it).
Uses the gh CLI (REST only).
"""
import json, os, subprocess
from . import ROOT, BUILD, templates
from .config import load_episode, save_episode, Niche
from .voice import saved


def gh(*args, input=None):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, input=input)
    if r.returncode != 0: raise RuntimeError(f"gh api {' '.join(args[:3])}: {r.stderr[:400]}")
    return json.loads(r.stdout) if r.stdout.strip() else {}


def repo():
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return os.environ.get("GITHUB_REPOSITORY") or "/".join(url.rstrip("/").removesuffix(".git").split("/")[-2:])


def send(ep_path, base="main"):
    ep = load_episode(ep_path); niche = Niche(ep["niche"])
    out = ROOT / "output" / niche.slug / ep["id"]
    if not (out / "reel.mp4").exists(): raise SystemExit("build it first: python -m engine build " + ep_path)
    branch = f"reel/{niche.slug}/{ep['id']}"
    sh = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
    sh("git", "checkout", "-B", branch, base)   # always from base, so two reels on one day don't stack
    voice_dir = saved.save(ep, niche, BUILD / niche.slug / ep["id"])
    ep["status"] = "ready"; ep["review"] = {"voice": str(voice_dir.relative_to(ROOT))}
    save_episode(ep)
    sh("git", "add", "-A", ep_path, str(voice_dir), str(niche.data), "inbox")
    sh("git", "commit", "-m", f"reel({niche.slug}): {ep['id']} for approval")
    sh("git", "push", "-u", "origin", branch)
    meta = json.load(open(out / "meta.json"))
    hook = templates.get(ep["template"]).hook_voice(ep)
    body = "\n".join([
        f"**{niche['name']}** · {ep['id']} · {meta['duration']:.0f}s · voice {meta['voice']} · visuals {meta['visuals']['provider']}",
        "", "▶️ Watch: open the **render preview** check below, then its **Summary** page, and download the `reel` file. It is ready a few minutes after this PR opens.", "",
        "**Merge = approve.** It posts at the page's next free slot (" + ", ".join(niche.get("post_times_ist") or [niche["post_time_ist"]]) + " IST). Close = reject; comment why so the next run learns.",
        "", "### Hook", hook, "", "### Facts",
        *[f"- {f['claim']} — [{f['source']}]({f['url']})" for f in ep.get("facts", [])],
        "", "### Why this topic", ep.get("source_signal", {}).get("reason", ""),
        "", "### Caption", "```", (out / "caption.txt").read_text(encoding="utf-8"), "```"])
    pr = gh(f"repos/{repo()}/pulls", "-f", f"title=Reel: {niche['name']} · {ep['id']}", "-f", f"head={branch}", "-f", f"base={base}", "-f", f"body={body}")
    sh("git", "checkout", base)
    print(pr.get("html_url"))
    return pr
