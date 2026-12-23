# Daily run (what the scheduled Claude session does every morning)

Runs in a Claude Code cloud session on a daily schedule (no laptop needed). `reels_per_day` reels per enabled
page (default 1; Growth Works = 2, posted at its two `post_times_ist` slots).

```
git checkout main && git pull
sudo apt-get update -q && sudo apt-get install -y -q libegl1 libgl1 ffmpeg   # skia (2D scenes) needs these in cloud containers
pip install -r requirements.txt && ./scripts/setup_vendor.sh
python -m engine status
```
For each enabled page (`python -m engine status` shows `enabled=True`: a page's `niche.yaml`, or `pages.yaml`
in a fork that runs its own pages, see `pages.example.yaml`):
1. If a browser scout report for today is waiting in `inbox/` (pushed from the laptop), store it:
   `python -m engine scout-ingest inbox/<file>.json --niche <page>` and delete the inbox file.
2. Read the comments on reel PRs closed without merging in the last 7 days (rejections) and the
   page's `data/<page>/LEARNINGS.md`. Treat rejection reasons as rules for today.
3. `python -m engine plan --niche <page>` → follow `engine/writer/GUIDE.md` to write the episode JSON for
   tomorrow (`reels_per_day` of them: each a different topic cluster and format; the brief lists the arc picks). If `niches/<page>/episodes/<tomorrow>-*.json` already exists (pre-written arc, e.g. Kids Body
   Club week 1), don't write a new one: use that file (re-check sources if it is older than 30 days).
   If the page has a `draft` episode dated before tomorrow that never got a review PR (e.g. a sample shipped
   with a new page), rename it to tomorrow's date (file name + `id`) and use it instead of writing a new one.
   Skip tomorrow once open or merged `reel/<page>/<tomorrow>-*` PRs already cover `reels_per_day`.
4. `python -m engine check <episode> --online` until it PASSES (fix, don't argue with the checker).
5. `python -m engine build <episode> --stills`, look at the stills (hook legible? chart readable? nothing
   under the Instagram buttons?), fix, then `python -m engine build <episode>`.
6. `python -m engine review <episode>` → commits the episode + its voice track (`niches/<page>/voice/<id>/`) and opens the
   approval PR. GitHub renders the video from those (the "render preview" check on the PR, and again when it posts), so
   nothing is uploaded from here. The cloud session is not allowed to create GitHub releases; don't try.
   If you change a spoken line after the build, build and review again (a stale voice is refused).
7. Report the PR link(s) in one short message, with the built reel.mp4 files attached so they can be watched right away.

If the build printed "using fallback narrator", say so at the top of the PR description (the page's
main voice, e.g. ElevenLabs, wasn't reachable).
If anything fails, open the PR anyway with what you have and say what failed in its description.
Never merge your own reel PR: merging is the human approval.
