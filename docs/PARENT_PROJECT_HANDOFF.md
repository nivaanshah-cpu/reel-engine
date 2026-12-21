# The Parent Project: run the reel engine from your own account

This guide is for whoever runs **@theparentproject.co**. When you finish it, your own copy of this
repo makes one reel a day for the page, you approve each one with one tap, and GitHub posts it at
8 PM IST. Nothing here touches anyone else's accounts or keys.

Budget about **1 hour** at a laptop, plus up to a day of waiting for Meta (step 4).
No coding. Everything is clicks in GitHub, Meta, ElevenLabs and Claude.

---

## What happens every day (once it's set up)

```
 ~9:00 AM   Your Claude scheduled task wakes up (in the cloud, laptop can be off)
            → picks today's topic (first week is pre-planned, then it uses what works)
            → writes the Hindi script, checks every fact against its source
            → records the voice with ElevenLabs, draws the 2D reel, adds music + captions
            → opens a "pull request" in your copy of the repo: the video + caption, ready to watch
 Any time   You watch it on your phone (GitHub app or the email GitHub sends you)
            → like it?  tap "Merge"   = approved
            → don't?    tap "Close" and write why in a comment (tomorrow's run reads it)
 8:00 PM    GitHub posts the approved reel to @theparentproject.co (only approved ones, max 1 a day)
 Next 8:30  GitHub pulls the reel's views/saves/shares; the next scripts lean on what worked
```

Nothing is ever posted without your Merge.

## What you'll need

| Thing | Cost | Why |
|---|---|---|
| GitHub account | free | holds your copy of the engine and your Instagram keys (as hidden "secrets") |
| Claude plan with Claude Code (Pro or higher) | your plan | the daily run that makes the reels |
| ElevenLabs plan (Starter or higher) | from ~$6/month | the voice. One reel ≈ 400 characters, so Starter covers a month easily. Starter+ allows commercial use. |
| Instagram **Professional** account (Creator or Business) linked to a Facebook Page | free | needed for automatic posting |
| A laptop browser for the setup | | phone works for daily approvals afterwards |

---

## Step 1. Copy the repo to your GitHub (2 minutes)

1. Sign in to github.com.
2. Open **github.com/nivaanshah-cpu/reel-engine** and click **Fork** (top right) → **Create fork**.
   You now have `github.com/<you>/reel-engine`.
   - A fork of a public repo is public too: the code and the review videos can be seen by anyone
     with the link (your keys never can). If you want it private instead, ask Nivaan to add you as a
     collaborator and use GitHub's **Import repository** to make a private copy; updating it later
     takes one extra step (ask Claude).
3. In your fork, open the **Actions** tab and click **"I understand my workflows, go ahead and enable them"**.
   (GitHub switches timers off in new forks until you do this.)

## Step 2. Tell your copy to run only The Parent Project (2 minutes)

1. In your fork on github.com, click **Add file → Create new file**.
2. Name it `pages.yaml` and paste:
   ```yaml
   run: [the-parent-project]
   publish: []
   ```
3. **Commit changes** (to `main`).

`run` = which pages your daily run makes reels for. `publish` stays empty until the test in step 6
passes, so nothing can post yet. You never need to edit the `niches/the-parent-project/` files to
go live, which keeps updates from Nivaan's repo painless.

## Step 3. ElevenLabs voice (10 minutes)

1. In ElevenLabs, open **Voices → Voice Library**, filter **Language: Hindi**, and pick a voice
   you like for the page (warm, clear, mom-to-mom). Click **Add to my voices**.
   The pack starts with "Monika Sogam" (female, Hindi) which was the best-reviewed of the ones we tested.
2. In **My Voices**, open the voice → **⋯ → Copy voice ID**.
3. In your fork, open `niches/the-parent-project/niche.yaml`, click the ✏️ pencil, find
   `eleven_female:` under `voice → presets`, and replace the `voice_id:` value with yours.
   Commit to `main`. (Want a male voice? Paste it into `eleven_male` and change `narrator: eleven_female`
   to `narrator: eleven_male`.)
4. Create an API key: ElevenLabs → **Developers → API keys → Create**. Give it the
   **Text to Speech** permission. Copy it somewhere safe for step 5. Never paste it into a file,
   a pull request, an issue or a chat.

If the key is ever missing or blocked, the reel still gets made with a free backup voice (Veena,
"maitri") instead of failing, and the pull request says so. Then fix the key and re-run.

## Step 4. Instagram posting keys (30 minutes + Meta's wait)

Follow [SETUP.md → Instagram posting](SETUP.md#instagram-posting--insights-when-the-page-account-exists)
for @theparentproject.co. Short version:

1. Instagram app → Settings → **Account type** → switch to **Creator** or **Business**.
2. Link it to a **Facebook Page** (Accounts Center → Accounts → add the Page).
3. At **developers.facebook.com** create an app (type **Business**), add **Instagram Graph API**.
   In **Business Settings → System users**, create a system user, give it the app, the Page and the
   Instagram account, and **Generate token** with: `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights`, `pages_read_engagement`, `pages_show_list` (`business_management` if asked).
   System-user tokens don't expire.
4. Find the Instagram user id: Graph API Explorer → `me/accounts?fields=instagram_business_account`
   → copy the `id` inside `instagram_business_account`.
5. In your fork: **Settings → Secrets and variables → Actions → New repository secret**. Add:
   - `IG_USER_ID_TPP` = the id from 4
   - `IG_TOKEN_TPP` = the token from 3

## Step 5. The daily Claude run (10 minutes)

1. Open **claude.ai/code** signed in to *your* Claude account. Connect GitHub when it asks
   (claude.ai/connect-github) and install the **Claude** GitHub App on your fork.
2. Set up the cloud environment the run will use (claude.ai/code → environment settings, the gear
   beside the environment):
   - **Network access:** keep the default list and add these under **Allowed domains**:
     `api.elevenlabs.io` (the voice), and the fact sources the checker opens:
     `ods.od.nih.gov`, `www.aao.org`, `www.hopkinsmedicine.org`, `www.who.int`, `www.nichd.nih.gov`,
     `newsinhealth.nih.gov`, `medlineplus.gov`, `jcsm.aasm.org`, `www.indianpediatrics.net`,
     `pmc.ncbi.nlm.nih.gov`, `www.ncbi.nlm.nih.gov`.
   - **The ElevenLabs key:** add it as a **Network secret** for `api.elevenlabs.io` (header `xi-api-key`)
     if that section is offered, and also add an environment variable `ELEVENLABS_API_KEY=dummy` so the
     engine knows a key exists. If there's no Network secrets section, put the real key in the environment
     variable `ELEVENLABS_API_KEY` instead.
   - **Setup script:** `apt-get update && apt-get install -y ffmpeg libegl1 libgl1`
3. Create a **scheduled task**: repository = your fork, schedule = **daily 09:00 IST**, environment =
   the one above, prompt:
   > Follow ops/DAILY_RUN.md.
4. Run it once by hand (**Run now**). In ~20–30 minutes a pull request called
   `Reel: The Parent Project · ...` appears in your fork. Open it, watch the video.

## Step 6. Test posting, then switch it on

1. Fork → **Actions → "publish approved reels" → Run workflow**: page = `the-parent-project`,
   tick **dry_run**. Green = your keys work (it downloads the reel but doesn't post).
2. Edit `pages.yaml` → `publish: [the-parent-project]` → commit.
3. From now on: Merge a reel PR before 8 PM and it posts that evening.

## Getting updates from Nivaan's repo

When Nivaan improves the engine (new looks, better voices), open your fork on github.com and click
**Sync fork → Update branch**. Your `pages.yaml`, voice id and secrets stay as they are.

## If something goes wrong

| You see | Do this |
|---|---|
| No PR in the morning | Claude → your scheduled task → open the last run and read the error. Usually a missing setup script line or GitHub App not installed on the fork. |
| PR says "fallback narrator" | ElevenLabs key missing or `api.elevenlabs.io` not in Allowed domains (step 5.2). |
| Merged but not posted | Actions → "publish approved reels" → latest run → read the red step. Usually `publish:` in `pages.yaml` doesn't list the page, or a secret name is mistyped (`_TPP` at the end). |
| A fact looks wrong | Close the PR with a comment saying which line. Every fact's source and exact quote is in the episode file (`niches/the-parent-project/episodes/…json`, `facts`). |

## The rules every reel follows (already built into the checker)

- Under 40 seconds. Hindi voice, Hinglish captions, dark stage → bright payoff, sources on screen.
- Every number and claim has a source with an exact quote; the checker blocks anything without one.
- No "makes your child taller", no supplements, no diagnosis, no body/weight talk, no fear or shame.
- Height-led: about 5 of 7 reels a week are height and growth science (formula, growth plates, sleep,
  bones, myths), always honest: estimates with their range, never "this makes your child taller".
- No real children's photos or names; the family on screen is drawn in code.
- No Kazoom or any other brand.
