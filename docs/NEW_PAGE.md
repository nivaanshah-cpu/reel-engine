# Launch a new page in a new niche

A new Instagram page = one new folder in `niches/`. No code. Budget about an hour for steps 1–5 and a
day for the Instagram account setup (step 7), because Meta's approvals can be slow.

> **Shortcut:** if you have access to the project's Claude thread, just say
> *"new page for &lt;audience + topic&gt;"*. Claude does steps 1–6 and opens a pull request for you to check.
> The rest of this page is for doing it yourself.

## What you need

- A GitHub account that the repo owner has added as a collaborator (repo → Settings → Collaborators).
- A computer browser for steps 1–5 (a phone works for approving, but editing folders is easier on a laptop).
- No installs. Everything below happens on github.com.

## Step 0: decide the page on paper (10 minutes)

Write down, in one line each:

1. **Who it's for** and **who it must not attract** (e.g. "moms of 4–8 year olds; not teens").
2. **The promise**: what a follower gets every day ("one tiffin idea under 10 minutes").
3. **Language**: Hindi, English or Hinglish.
4. **5–10 Instagram accounts** that already win with this audience. These are what the scout studies.
5. **10+ topic ideas**, each with a real source in mind (a government, university or medical body page).
6. **A look that differs from the other pages**: two or three colours, a font, and male or female narrator.

## Step 1: copy a page folder

The easiest way is the browser editor that GitHub has built in:

1. Open the repo on github.com and press the **`.`** (full stop) key. A code editor opens in your browser
   (github.dev).
2. In the file list on the left, open `niches/`.
3. Right-click the page that's closest to what you want and pick **Copy**:
   - `kids-body-club` for a 2D cartoon explainer (characters, chapters, sourced facts).
   - `_template` for a blank start (simple chart format).
4. Right-click `niches/` → **Paste**, then right-click the copy → **Rename** to your page's slug:
   lowercase, dashes, no spaces, e.g. `tiffin-time`.
   If Copy or Paste is greyed out, ask Claude to copy the folder for you, then carry on from step 2.
5. Inside the new folder, delete the old page's files in `episodes/` (keep the empty folder, or delete it;
   the daily run creates it).

## Step 2: edit `niche.yaml` (the page's settings)

Open `niches/<your-slug>/niche.yaml`. Change only the values after the colons. Keep the spacing at the
start of each line exactly as it is (YAML cares about indentation). Lines starting with `#` are notes.

| Setting | What to put | Example |
|---|---|---|
| `enabled` | `false` for now. Set to `true` in step 8. | `enabled: false` |
| `name` | The page's display name | `"Tiffin Time"` |
| `handle` | The Instagram handle | `"@tiffintime.in"` |
| `secrets_prefix` | A short code in CAPITALS, unique per page. Used to name its passwords. | `TT` |
| `language` | `hi`, `en` or `hinglish` | `hi` |
| `audience` | Who it's for and who to avoid (from step 0) | |
| `promise` | One line from step 0 | |
| `post_time_ist` | When it posts. Keep each page at least 30 minutes apart. | `"20:00"` |
| `post_times_ist` + `reels_per_day` | Optional: more than one reel a day. A list of slots and how many reels the daily run makes. | `["17:00", "20:30"]`, `2` |
| `visuals` → `scene_defaults` → `theme` | Optional: colours of the chapter pills, stamp, lock badge, captions and CTA (see `growth-works`). `chapter_colors` gives each chapter pill its own colour; `stamp`, `plate`, `label_pill`, `sparkles` also work. Backgrounds: `stage_dark`, `stage_blue`, `sky_bright`, `sky_night`, `sky_dawn`, `navy_play`, `sky_play`. | `accent: "#F2A65A"` |
| `writing` | Optional: the page's own writing rules (e.g. simple words, one everyday comparison). Printed in every daily brief. | `- "Short everyday Hindi"` |
| `max_duration_s` | Reel length cap. Must be under 40. | `36` |
| `templates` | Which formats it uses: `story_2d`, `age_chart`, `age_chart_2d`, `quiz`, `myth_fact`, `swap_cards`, `list_cards` | `[story_2d, quiz]` |
| `voice` → `narrator` | `female` or `male` (in `kids-body-club`'s copy). Pick a different voice from the other pages. | `male` |
| `brand` → `palette` | Colours as hex codes (use a colour picker site). **Must differ from other pages.** | `accent: "#FF7A00"` |
| `brand` → `fonts` | Font files in the repo: `Poppins-Black.ttf`, `Poppins-ExtraBold.ttf`, `Poppins-Bold.ttf`, `Mukta-ExtraBold.ttf`, `Mukta-Bold.ttf`, `Baloo2.ttf`, `Anton-Regular.ttf` (Anton is English-only) | |
| `cta` | The comment keyword and save text at the end of each reel | `keyword: "TIFFIN"` |
| `hashtags_pool` | 5–10 hashtags for this niche | |

If you copied `kids-body-club`, also update its `format:` block (chapters, lock badge text, payoff) and
the long comment at the top so the next person knows what the page is.

## Step 3: edit `watch.yaml` (what the scout studies)

- `accounts`: your 5–10 accounts from step 0, each with a short `why`.
- `hashtags`: 4–6 niche hashtags.
- `search_terms`: what your audience would type into Instagram search, in Hindi and English.

## Step 4: edit `topics.yaml` (the topic bank)

The planner uses these when scouting finds nothing better. Aim for 10+. Each topic:

```yaml
  - id: short-name-with-dashes
    cluster: group-name          # topics in the same group are scored together by the learner
    status: source_needed        # change to "ready" once the source + exact quote are pasted in
    idea: "One or two lines: the hook question and the payoff."
    source: "Who said it (e.g. ICMR-NIN Dietary Guidelines 2024)"
    url: https://link-to-the-exact-page
    quote: "Copy-paste the exact sentence from that page that backs the claim."
```

The quote must be word-for-word: the fact checker opens the link and looks for it.

## Step 5: page rules (optional) and commit

- `rules.yaml` holds extra banned words for this niche on top of the global ones. Delete it if you don't
  need it, or edit the patterns (ask Claude for help writing them).
- Save your changes: in github.dev, click the **Source Control** icon (third icon on the far left), type
  a message like "New page: Tiffin Time", choose **Create a new branch**, and then
  **Create Pull Request**. Ask the repo owner to review and merge it.

## Step 6: see a test reel (before any posting)

Ask Claude in the project thread: *"make a test reel for &lt;your-slug&gt; about &lt;topic id&gt;"*.
You get a review PR with the video. Fix colours, voice or topics in the settings until you like it.
Nothing posts while `enabled: false`.

## Step 7: the Instagram account and its passwords (page owner)

Follow [SETUP.md → Instagram posting](SETUP.md#instagram-posting--insights-when-the-page-account-exists).
In short:

1. Create the Instagram account; switch it to **Creator** or **Business**.
2. Link it to a Facebook Page.
3. Create a Meta app token for it (SETUP.md has the exact permissions).
4. In GitHub: repo → **Settings → Secrets and variables → Actions → New repository secret**. Add two:
   - `IG_USER_ID_<PREFIX>` (e.g. `IG_USER_ID_TT`)
   - `IG_TOKEN_<PREFIX>` (e.g. `IG_TOKEN_TT`)

Only the repo owner (admin) can add secrets. Send the values to them privately, never in a PR, an issue,
a file in the repo, or a chat that others can read. This repo is public.

5. Test without posting: **Actions → "publish approved reels" → Run workflow**, enter the page slug,
   tick **dry_run**.

## Step 8: turn on the schedule

1. Change `enabled: false` to `enabled: true` in `niche.yaml` and merge that change.
2. That's it. The daily run already loops over every enabled page, and the GitHub timers already post for
   every page that has secrets. From tomorrow, a reel PR for the new page arrives each morning.

(If the daily Claude run isn't set up at all yet, the repo owner creates it once: see
[SETUP.md → Daily run](SETUP.md#daily-run-one-time-for-the-whole-repo).)

## Two ways to work with other people

| | **Same repo** (recommended) | **Own copy (fork)** |
|---|---|---|
| How | The owner adds you as a collaborator; you add a folder in `niches/` | You fork the repo to your account and run it yourself |
| Daily run | The owner's one Claude run covers all pages | You set up your own Claude scheduled task (Pro plan or higher) |
| Secrets | The owner adds them | You add them in your fork |
| Improvements | Everyone gets every fix and learning automatically | You pull updates from the original yourself |
| Good for | A team running 3–4 pages together | Someone running their own pages independently |
| Turning pages on | `enabled: true` in the page's `niche.yaml` | a `pages.yaml` in the fork (see `pages.example.yaml`), no niche edits |

A worked example of the fork route: [PARENT_PROJECT_HANDOFF.md](PARENT_PROJECT_HANDOFF.md).

## Checklist

- [ ] Folder copied and renamed to the new slug
- [ ] `niche.yaml`: name, handle, prefix, audience, promise, post time, formats, voice, colours, CTA, hashtags
- [ ] `watch.yaml`: 5–10 accounts, hashtags, search terms
- [ ] `topics.yaml`: 10+ topics, at least 5 with `status: ready` (source + exact quote)
- [ ] Look and voice differ from the other pages
- [ ] Test reel approved by the team
- [ ] Instagram account (Creator/Business) + Facebook Page + token
- [ ] Two secrets added by the owner, dry run passed
- [ ] `enabled: true` merged

## For developers: adding a new format

A new template (format) is the only thing that needs code: add `engine/templates/<name>.py` with the
functions listed in `engine/templates/__init__.py`, register it in `REGISTRY`, and list it under
`templates:` in a page's `niche.yaml`. What the learner learns per template carries across pages.
