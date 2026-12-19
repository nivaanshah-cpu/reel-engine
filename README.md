# Reel Engine

One codebase that runs several faceless Instagram pages. Every day, for every page, it scouts what is
working in that page's niche, writes one sourced reel, renders it, asks a human to approve it, posts it,
measures it, and feeds the results back into tomorrow's topic and hook choice.

A new page is a new folder in `niches/` (no code changes). See [docs/NEW_PAGE.md](docs/NEW_PAGE.md).

## The daily loop

```
 08:00 IST  laptop (Claude desktop, built-in browser)  scout IG grids/reels  ─┐ inbox/*.json
 08:30 IST  GitHub Actions  daily-data.yml   insights + Graph API scout + learn ─┤ data/<page>/
 09:00 IST  Claude cloud scheduled run (ops/DAILY_RUN.md)                        │
              plan  →  write episode (writer/GUIDE.md)  →  check (facts + claims) │
              →  build (voice → visuals → render → mix → cover/caption)  →  review PR
 any time   you (phone): watch the video link in the PR → merge = approve, close = reject
 19:30 IST  GitHub Actions  publish.yml  posts the approved reel via the Instagram Graph API
```

| Stage | Code | Notes |
|---|---|---|
| Scout (browser) | `engine/scout/BROWSER_TASK.md` | look-only, logged-in browser on the laptop; parents vs teens read from comments |
| Scout (API) | `engine/scout/graph.py` | `business_discovery`: views/likes/comments of watched business accounts |
| Plan | `engine/plan.py` | outliers (views ÷ account median) + learnings + topic bank → brief; explore/exploit |
| Write | `engine/writer/GUIDE.md` | done by Claude in the daily run; facts need link + verbatim quote |
| Check | `engine/check.py`, `engine/rules/*.yaml` | banned claims (Kazoom brief), numbers need facts, disclosure, length, sameness |
| Voice | `engine/voice/` | `kokoro` (default), `parler` (better Hindi, needs HF token), `file` (recorded / paid TTS) |
| Visuals | `engine/visuals/` | `local` (your clips / AI character shots), `pexels` (stock), `paper` (fallback) |
| Templates | `engine/templates/` | `age_chart` (by-age table), `story_2d` (2D family scene + lesson), `swap_cards` (say this, not that), `list_cards` (numbered tips), `quiz` (ask your kid, countdown), `myth_fact` (stamped myth → sourced fact) |
| 2D scenes | `engine/visuals/toon2d.py` / `puppet.py` | contract: `render(scene, lines, duration, out_path, assets_dir, size)` → silent mp4 |
| Hook library | `engine/scout/hooks.py` | hooks from scouting tagged by pattern, ranked by outlier → `data/<page>/HOOKS.md` |
| Render | `engine/render.py` | Pillow + FFmpeg, parallel; ~1.5 min per 30 s reel on 4 CPUs |
| Review | `engine/review.py` | private GitHub pre-release with the exact mp4 + an approval PR |
| Publish | `engine/publish/instagram.py` | resumable upload (no public URL needed) → publish → log |
| Insights | `engine/insights.py` | day 1/3/7 snapshots: views, reach, saves, shares, watch time |
| Learn | `engine/learn.py` | per-feature scores (topic, hook style, template, voice, visuals) → `data/<page>/LEARNINGS.md` |

## Commands

```
pip install -r requirements.txt && ./scripts/setup_vendor.sh   # once
python -m engine status
python -m engine plan --niche umar-ke-hisaab
python -m engine check niches/umar-ke-hisaab/episodes/<id>.json --online
python -m engine build niches/umar-ke-hisaab/episodes/<id>.json [--stills]
python -m engine review niches/umar-ke-hisaab/episodes/<id>.json
```

## Where it runs and what it costs

- **Laptop**: only the Instagram browser scout (needs your logged-in session). Optional once the Graph
  API scout is live; it still sees personal accounts and comments, which the API doesn't.
- **Claude cloud scheduled run**: the creative part (pick, write, fact-check) and rendering. Uses your
  Claude plan, no API key.
- **GitHub Actions** (free 2,000 min/month on private repos): publish, insights, learn, PR checks.
  About 300–400 min/month per page.
- **Free by default**: Kokoro TTS, Pexels stock, procedural music, Poppins/Mukta fonts (OFL).
  Paid upgrades plug in without code changes: voice `file` provider (ElevenLabs/recorded), visuals
  `local` provider (AI character clips).

Setup steps: [docs/SETUP.md](docs/SETUP.md). Running it from your phone: [ops/PHONE.md](ops/PHONE.md).

## Pages in this repo
- `kids-body-club` (page 1, "Kids Body Club", @kidsbodyclub placeholder): nutrients as 2D workers inside the body (calcium builder, Vitamin D delivery,
  iron oxygen truck, night shift), Parent Project-style explainer: chapters, "2 cheezein, last mein" lock,
  source tags, under 40 s, dark stage to bright-sky payoff with a lime stamp, "Comment WORKER" CTA. Narrator voice:
  `voice.narrator: female|male` in its niche.yaml, or `REEL_NARRATOR=male python -m engine build ...`.
- `umar-ke-hisaab` (page 2): Hindi "by age" charts.
- `after6` (concept, disabled): evening moments as 2D scenes, swap cards, lists.
- `show-your-kid` (concept, disabled): dinner-table quizzes and myth vs fact.
- `_template`: copy to start a new page.
