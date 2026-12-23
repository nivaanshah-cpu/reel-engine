# Running it from your phone

Everything happens in the Claude project thread or the GitHub app. No laptop needed day to day
(the laptop only adds the browser scout).

## Approve a reel in 4 taps
1. Each morning the GitHub app notifies you: **"Reel: <page> · <date>"**. Tap it.
2. In the PR description, open the **render preview** check (ready a few minutes after the PR
   opens), go to its **Summary** and download the `reel` file (a zip with `reel.mp4` and `cover.jpg`). The daily
   message in the Claude thread also has the video attached, which is quicker on a phone.
3. **Looks good?** Scroll down, tap **Merge pull request → Confirm merge**. It posts itself at the page's
   evening slot. Nothing else to do.
4. **Not good?** Tap **Close pull request** and leave a one-line comment saying why ("hook too slow",
   "voice garbled at 0:12", "don't do sugar topics"). Tomorrow's run reads it and treats it as a rule.

Want a fix instead of a rejection? Comment on the PR (or tell Claude in the project thread) what to
change; a new version replaces the video in the same PR. Merge only the version you want posted.

Get notifications: GitHub app → profile → Settings → Notifications → turn on Pull requests, and
"Watch" the repo (repo page → Watch → All activity).

## Every day (automatic)
- 08:00 laptop scout (if the laptop is on) → 08:30 stats + API scout + learnings → 09:00 the daily run
  writes and renders each page's reel and opens one PR per page: "Reel: <page> · <date>".
- You get the PR notification in the GitHub app. The reel is attached in the Claude thread and in the PR's "render preview" check.

## What you do
| You want | Do this |
|---|---|
| Approve a reel | Merge its PR (GitHub app). It posts at the page's slot. |
| Reject a reel | Close the PR with a one-line reason. Tomorrow's run reads closed-PR comments as rules. |
| Change something before it posts | Comment on the PR or tell Claude in the thread: "redo the hook", "shorter", "use the kid quiz format", "different voice". |
| Post right now | GitHub → Actions → "publish approved reels" → Run workflow → episode id. |
| See how pages are doing | Ask Claude: "digest" (runs `python -m engine digest`), or open `data/<page>/LEARNINGS.md` and `HOOKS.md`. |
| Try a format on a page | Ask Claude: "make a <format> reel for <page> about <topic>". Formats: age_chart, story_2d, swap_cards, list_cards, quiz, myth_fact. |
| New page | Ask Claude: "new page for <audience/topic>" (follows docs/NEW_PAGE.md and opens a PR with the niche pack). |
| Pause a page | Ask Claude to set `enabled: false` for it, or edit niche.yaml in the GitHub app. |

## Choices you can flip any time (niche.yaml, no code)
- `templates:` which formats the page rotates through (the learner then favours what works).
- `voice:` provider (kokoro / parler / file), voice per speaker, kid `pitch`.
- `visuals.providers:` order of local clips / Pexels stock / plain background; `scene_renderer` for 2D.
- `post_time_ist`, `max_duration_s`, `brand.palette`, `brand.fonts`, `cta`, `hashtags_pool`.
- `learning.explore`: share of days spent testing something new (default 0.3).
