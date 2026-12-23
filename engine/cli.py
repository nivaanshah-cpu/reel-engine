"""python -m engine <command> ...

  plan      --niche N            today's brief: scout outliers, learnings, topic candidates (for the writer)
  check     EPISODE.json [--online]   fact + claim + format gate
  build     EPISODE.json [--stills]   render reel.mp4, cover.jpg, caption.txt into output/
            [--saved-voice]   use the voice track committed with the episode instead of the TTS model
  review    EPISODE.json         commit the episode + its voice track and open the approval PR
  scout-ingest FILE.json --niche N    validate + store a scout report (from the laptop browser task)
  scout-graph  [--niche N]       pull watched accounts via IG Graph API business_discovery
  hooks     [--niche N]          rebuild data/<n>/HOOKS.md (hook patterns ranked by outlier score)
  digest    [--niche N]          short phone-friendly summary: status, scout, hooks, learnings
  publish   [--niche N] [--due] [--episode ID]   post approved reels (GitHub Actions)
  insights  [--niche N]          pull metrics for posted reels
  learn     [--niche N]          update data/<n>/learnings.json + LEARNINGS.md
  status                         one line per page: next episode, last post, scout freshness
"""
import argparse, json, sys
from .config import Niche, all_niches, load_episode


def _niches(a):
    return [Niche(a.niche)] if getattr(a, "niche", None) else all_niches()


def main(argv=None):
    p = argparse.ArgumentParser(prog="engine", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan"); s.add_argument("--niche", required=True); s.add_argument("--json", action="store_true")
    s = sub.add_parser("check"); s.add_argument("episodes", nargs="+"); s.add_argument("--online", action="store_true")
    s = sub.add_parser("build"); s.add_argument("episode"); s.add_argument("--stills", action="store_true"); s.add_argument("--saved-voice", action="store_true"); s.add_argument("--workers", type=int)
    s = sub.add_parser("review"); s.add_argument("episode"); s.add_argument("--base", default="main")
    s = sub.add_parser("scout-ingest"); s.add_argument("file"); s.add_argument("--niche", required=True)
    s = sub.add_parser("scout-graph"); s.add_argument("--niche")
    s = sub.add_parser("hooks"); s.add_argument("--niche")
    s = sub.add_parser("digest"); s.add_argument("--niche")
    s = sub.add_parser("publish"); s.add_argument("--niche"); s.add_argument("--due", action="store_true"); s.add_argument("--episode"); s.add_argument("--dry-run", action="store_true"); s.add_argument("--needs-render", action="store_true")
    s = sub.add_parser("insights"); s.add_argument("--niche")
    s = sub.add_parser("learn"); s.add_argument("--niche")
    sub.add_parser("status")
    a = p.parse_args(argv)

    if a.cmd == "check":
        from .check import check
        bad = 0
        for path in a.episodes:
            ep = load_episode(path); errs, warns = check(ep, Niche(ep["niche"]), online=a.online)
            print(f"{'FAIL' if errs else 'PASS'}  {path}")
            for e in errs: print("  x", e)
            for w in warns: print("  !", w)
            bad += bool(errs)
        sys.exit(1 if bad else 0)
    if a.cmd == "build":
        from .check import check
        from .render import build
        ep = load_episode(a.episode); errs, warns = check(ep, Niche(ep["niche"]))
        if errs:
            print("check failed:", *errs, sep="\n  x "); sys.exit(1)
        build(a.episode, workers=a.workers, stills_only=a.stills, saved_voice=a.saved_voice); return
    if a.cmd == "review":
        from .review import send
        send(a.episode, base=a.base); return
    if a.cmd == "plan":
        from .plan import brief
        b = brief(Niche(a.niche))
        print(json.dumps(b, ensure_ascii=False, indent=1) if a.json else b["text"]); return
    if a.cmd == "scout-ingest":
        from .scout.ingest import ingest
        print(ingest(Niche(a.niche), a.file)); return
    if a.cmd == "scout-graph":
        from .scout.graph import run
        for n in _niches(a): print(n.slug, run(n))
        return
    if a.cmd == "hooks":
        from .scout.hooks import build as hb
        for n in _niches(a): print(n.slug, hb(n))
        return
    if a.cmd == "digest":
        from .plan import status
        from .scout.hooks import build as hb
        from .learn import load
        for n in _niches(a):
            print(status(n)); print("  hooks:", hb(n)); print("  learn:", load(n).get("summary", "no posts measured yet").replace("\n", "\n         "))
        return
    if a.cmd == "publish":
        from .publish.instagram import publish_due, needs_render
        if a.needs_render:   # last line is true/false for the workflow
            print(str(any([needs_render(n, episode_id=a.episode, dry=a.dry_run, only_due=a.due) for n in _niches(a)])).lower()); return
        for n in _niches(a): publish_due(n, episode_id=a.episode, dry=a.dry_run, only_due=a.due)
        return
    if a.cmd == "insights":
        from .insights import pull
        for n in _niches(a): print(n.slug, pull(n))
        return
    if a.cmd == "learn":
        from .learn import learn
        for n in _niches(a): print(n.slug, learn(n)["summary"])
        return
    if a.cmd == "status":
        from .plan import status
        for n in all_niches(enabled_only=False): print(status(n))
