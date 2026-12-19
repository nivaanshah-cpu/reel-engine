# Daily run (what the scheduled Claude session does every morning)

Runs in a Claude Code cloud session on a daily schedule (no laptop needed). One reel per enabled page.

```
git checkout main && git pull
pip install -r requirements.txt && ./scripts/setup_vendor.sh
python -m engine status
```
For each enabled page (`niches/*/niche.yaml` with `enabled: true`):
1. If a browser scout report for today is waiting in `inbox/` (pushed from the laptop), store it:
   `python -m engine scout-ingest inbox/<file>.json --niche <page>` and delete the inbox file.
2. Read the comments on reel PRs closed without merging in the last 7 days (rejections) and the
   page's `data/<page>/LEARNINGS.md`. Treat rejection reasons as rules for today.
3. `python -m engine plan --niche <page>` → follow `engine/writer/GUIDE.md` to write the episode JSON.
4. `python -m engine check <episode> --online` until it PASSES (fix, don't argue with the checker).
5. `python -m engine build <episode> --stills`, look at the stills (hook legible? chart readable? nothing
   under the Instagram buttons?), fix, then `python -m engine build <episode>`.
6. `python -m engine review <episode>` → opens the approval PR with the video link.
7. Report the PR link(s) in one short message.

If anything fails, open the PR anyway with what you have and say what failed in its description.
Never merge your own reel PR: merging is the human approval.
