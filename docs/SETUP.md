# Setup checklist

## Needed for better test reels (5 minutes, phone is fine)
1. **Pexels API key** (free): sign up at pexels.com → "Image & Video API" → copy the key.
   Add it as environment variable `PEXELS_API_KEY` in the Claude Code cloud environment settings.
   Without it, reels fall back to the plain textured background.
2. **Hugging Face token** (free, optional, for a more natural Hindi voice): create an account at
   huggingface.co, open `ai4bharat/indic-parler-tts`, accept the terms, create a read token, add it as
   `HF_TOKEN` in the same environment settings. Then set `voice.provider: parler` in the page's niche.yaml.

## Laptop (only for daily Instagram scouting)
1. Keep the Claude desktop app installed and signed in; Instagram logged in inside its built-in browser.
2. Install Git for Windows (`winget install Git.Git`), then `git clone https://github.com/nivaanshah-cpu/reel-engine`
   and sign in when Git asks (Git Credential Manager opens a browser).
3. In the Claude desktop app, create a scheduled task, daily 08:00, working folder = the clone, prompt:
   "Follow engine/scout/BROWSER_TASK.md for every enabled page." The laptop must be on and the app open.

## Instagram posting + insights (when the page account exists)
1. Create the page's Instagram account; switch it to a **Creator** or **Business** account.
2. Create a Facebook Page and link it to the Instagram account (Instagram → Settings → Accounts Center).
3. At developers.facebook.com create an app (type Business), add **Instagram Graph API / Instagram
   with Facebook Login**. In Business Settings create a **System User**, give it the app + the Page +
   the Instagram account, and generate a token with: `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights`, `pages_read_engagement`, `pages_show_list` (`business_management` if asked).
   System-user tokens don't expire.
4. Find the Instagram user id: Graph API Explorer → `me/accounts?fields=instagram_business_account`.
5. GitHub → repo Settings → Secrets and variables → Actions: add `IG_USER_ID_<PREFIX>` and `IG_TOKEN_<PREFIX>`
   (`<PREFIX>` = `secrets_prefix` in the page's niche.yaml, e.g. `IG_USER_ID_KBC` / `IG_TOKEN_KBC` for Kids Body Club).
   Only the repo owner can add secrets; collaborators send the values to the owner privately.
6. Actions → "publish approved reels" → Run workflow with dry_run ticked to test.

Until step 5 is done you can still post by hand: open the PR's video link, download reel.mp4 + caption.

## Daily run (one time, for the whole repo)
One Claude Code cloud scheduled task makes the reels for every enabled page. Create it once:
1. Go to claude.ai/code → scheduled tasks (or type `/schedule` in a Claude Code session). Needs a Pro plan or higher.
2. Repository: this repo. Schedule: daily 09:00 IST. Prompt: "Follow ops/DAILY_RUN.md."
3. In the task's cloud environment, add this setup script so 2D scenes render:
   `apt-get update && apt-get install -y ffmpeg libegl1 libgl1`
4. Runs count against the owner's Claude usage, and the review PRs appear under the owner's GitHub name.

The GitHub Actions timers (`daily-data.yml`, `publish.yml`) start by themselves once they are on `main`.
GitHub pauses scheduled workflows in a public repo after 60 days without commits; the daily data commits
keep it active.

## Good to know: this repo is public
Anyone can read the code, the niche packs and the review videos (the "render preview" downloads on each PR). Don't put
passwords, tokens, phone numbers or private notes in files, PRs or comments; use GitHub secrets.
