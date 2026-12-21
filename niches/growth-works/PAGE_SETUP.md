# Growth Works: Instagram page kit + setup

Independent page (not labelled as Kazoom, never mentions Kazoom). 2 reels a day, at 5:00 PM and 8:30 PM IST.

## Profile

| Field | Use |
|---|---|
| Username | `growthworks` (no profile there on 21 Dec 2026). Backups, also free then: `growthworks.kids`, `growthworkskids`, `growthworksindia`, `growthworks_in`. Taken: `growth.works`, `growthworks.co`, `growthworks.in`, `thegrowthworks`. Only Instagram's sign-up box gives the final answer. |
| Name (searchable, max 64) | `Growth Works · Height & Haddi Science` |
| Category | Education |
| Profile picture | [`profile/profile-picture.png`](profile/profile-picture.png): the official logo (arc emblem + GROWTH WORKS) in navy #000078 on cream #FFFCF6, redrawn as vector. Emblem-only option: `profile/profile-picture-emblem.png`. If you have the original high-res logo file, use that instead. |
| Link | Leave empty until the free chart/WhatsApp link exists |

**Bio (max 150 characters), pick one:**

1. `Height, haddi aur growth ka sach 🌙🦴` / `Har fact ka source screen par` / `Roz 2 reels · 5 PM + 8:30 PM` / `Comment GROWTH 👇`
2. `Bachchon ki growth ka science, bina jhoothe promise` / `Haddi · Height · Vitamins` / `Sources har reel mein 📚`
3. `How kids grow, honestly 🌙` / `Growth plates, haddi bank, vitamin myths` / `Hindi mein, 40 sec se kam`

## Highlights (covers in `profile/`)

| Highlight | Cover | What goes in |
|---|---|---|
| MYTH YA FACT | highlight-height-myths.png | myth reels + quiz stickers |
| GROWTH PLATES | highlight-growth-plates.png | how bones grow, growth spurt |
| HADDI BANK | highlight-haddi-bank.png | bone + calcium reels |
| VITAMINS | highlight-vitamins.png | nutrient reels |
| NEEND | highlight-neend.png | sleep + growth hormone |
| SOURCES | highlight-sources.png | one story listing every source page |

## Create the account (phone, about 15 minutes)

1. Instagram app → your profile → tap your username at the top → **Add Instagram account** → **Create new account**.
   Use a new email (e.g. a Gmail made for the page), not your personal one.
2. Username `growthworks` (backups above). Add the name, the profile picture and a bio.
3. **Settings → Account type and tools → Switch to professional account → Creator** (or Business), category Education.
   Keep the account **public**.
4. Post 3 reels before telling anyone about the page (the first 3 from the review PRs), then make the highlights.

## Connect it for auto-posting (laptop, about 30 minutes; Meta can take a day to approve)

The repo posts through Meta's Graph API, which needs a Facebook Page linked to the Instagram account.

1. Facebook → **Pages → Create new Page** named "Growth Works" (category Education). Nothing needs posting there.
2. Instagram → **Settings → Accounts Center → Accounts → Add accounts** → add the Facebook profile that owns the Page, then
   Facebook Page settings → **Linked accounts → Instagram → Connect** and pick `growthworks`.
3. Go to **business.facebook.com** → create a Business portfolio ("Growth Works") → add the Page and the Instagram account to it.
4. Go to **developers.facebook.com → My Apps → Create app** → type **Business** → add the product **Instagram** (API setup with
   Facebook login). Link the app to the Business portfolio.
5. Business settings → **Users → System users → Add** (Admin) → **Assign assets**: the app, the Page, the Instagram account
   (full control) → **Generate new token** for the app with: `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights`, `pages_read_engagement`, `pages_show_list` (`business_management` if asked).
   Set expiry to **Never**. Copy the token somewhere private.
6. Find the Instagram user id: developers.facebook.com/tools/explorer → paste the token →
   `me/accounts?fields=instagram_business_account` → Submit → copy the `id` inside `instagram_business_account`.
7. GitHub → this repo → **Settings → Secrets and variables → Actions → New repository secret**, add two:
   `IG_USER_ID_GW` (the id from step 6) and `IG_TOKEN_GW` (the token from step 5).
   Never paste these in a chat, PR, issue or file: the repo is public.
8. Tell Claude "Growth Works secrets are in". Claude flips `publish: true` in `niche.yaml` and runs a dry-run test
   (Actions → "publish approved reels" → Run workflow → niche `growth-works`, dry run ticked).

## How the 2 reels a day work

- Every morning the scheduled Claude run writes and renders 2 reels for the next day (`reels_per_day: 2`) and opens
  one review PR per reel. **Merging a PR = approval.**
- The publish workflow posts the oldest approved reel after 5:00 PM and the next one after 8:30 PM
  (`post_times_ist` in `niche.yaml`). Approve one only and only the 5 PM slot posts.
- Week 1 topics are in `niche.yaml` (`arc`); the full bank is `topics.yaml` (20 topics, 11 with checked sources).
