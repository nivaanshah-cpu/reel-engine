# How Reel Engine works (no coding needed)

This guide is for anyone helping run the pages. You don't need to code. You need a GitHub account,
the GitHub app on your phone, and about 15 minutes to read this once.

## The idea in one paragraph

Reel Engine is a small robot team that makes **one short reel per day for each Instagram page**.
Each morning it checks what is doing well on Instagram in that page's topic, picks a topic, writes a
script with real sources, checks the facts, records a voice, animates a 2D cartoon, and puts the
finished video on your phone for approval. You tap **approve** or **reject**. Approved reels post
themselves in the evening. A week later it looks at how each reel did and leans toward what worked.

The robot is the same for every page. What makes each page different is its **niche pack**: a folder of
settings (who the page is for, the voice, colours, fonts, topics, accounts to learn from).
A new page = a copied and edited folder. Nobody touches the code.

## The daily loop

```mermaid
flowchart TD
    A["🔎 1. Scout<br/>What is trending in this niche?<br/>(morning)"] --> B["🗂️ 2. Plan<br/>Pick today's topic and format"]
    B --> C["✍️ 3. Write<br/>Hook + script, every fact with a source"]
    C --> D{"✅ 4. Fact check<br/>Sources real? Banned words?<br/>Under 40 seconds?"}
    D -- "problem found" --> C
    D -- "passes" --> E["🎙️ 5. Voice<br/>Text-to-speech in Hindi"]
    E --> F["🎬 6. Render<br/>2D cartoon, captions,<br/>music, sound effects"]
    F --> G["🖼️ 7. Cover + caption<br/>+ hashtags"]
    G --> H["📱 8. Approve<br/>You watch it on your phone<br/>Merge = yes, Close = no"]
    H -- "yes" --> I["📤 9. Publish<br/>Posts itself at the page's time<br/>(evening)"]
    H -- "no + one-line reason" --> K
    I --> J["📊 10. Measure<br/>Views, saves, shares<br/>after 1, 3 and 7 days"]
    J --> K["🧠 11. Learn<br/>Which topics, hooks and formats work?"]
    K --> B
```

### What each step does, in plain words

| # | Step | What happens | Who/what does it |
|---|---|---|---|
| 1 | **Scout** | Looks at accounts in the niche and finds reels doing far better than that account usually does ("outliers"). Saves their hooks. | Claude on the laptop browser (08:00 IST) and a GitHub job (08:30 IST) |
| 2 | **Plan** | Picks today's topic: mostly what is working, sometimes something new to test (about 3 days in 10). | Claude's daily run (09:00 IST) |
| 3 | **Write** | Writes the reel: a big question hook, 2–3 short chapters, a "2 cheezein" payoff. Every number needs a source link and an exact quote from that source. | Claude's daily run |
| 4 | **Fact check** | A checker opens every source link and confirms the quote is really there. It blocks banned claims (medical promises, weight talk about kids, fake "doctors recommend") and anything 40 seconds or longer. | The engine (code) |
| 5 | **Voice** | Turns the script into a Hindi voice with a free text-to-speech model. | The engine |
| 6 | **Render** | Draws the 2D characters and props frame by frame, adds word-by-word captions, music and sound effects, and makes a 9:16 video. | The engine (about 3 minutes) |
| 7 | **Cover + caption** | Makes the cover image, the post caption with sources, and hashtags. | The engine |
| 8 | **Approve** | Opens a "pull request" on GitHub: an approval request with a video preview. You watch and decide. | **You**, on your phone |
| 9 | **Publish** | At the page's post time, builds the reel you approved (same script, same voice recording) and posts it to Instagram. | A GitHub job (every 30 min, 17:30–22:00 IST) |
| 10 | **Measure** | Pulls views, reach, saves, shares and watch time. | A GitHub job (daily) |
| 11 | **Learn** | Scores each choice (topic, hook style, format, voice) and writes the results to a notes file that tomorrow's plan reads. | A GitHub job (daily) |

## Who does what

```mermaid
flowchart LR
    L["💻 Laptop<br/>(optional)<br/>Browser scout"] --> R[("📁 GitHub repo<br/>code + niche packs<br/>+ data")]
    GA["⚙️ GitHub Actions<br/>publish · stats · learn"] <--> R
    CL["☁️ Claude cloud run<br/>plan · write · check · render"] <--> R
    R --> PH["📱 You<br/>approve on phone"]
    GA --> IG["📸 Instagram"]
```

- **The GitHub repo** is the shared folder everything lives in: the code, each page's settings, and
  every reel's script and results.
- **Claude's cloud run** is the "creative team". It runs on a schedule in the cloud, so no laptop needs
  to be on. One run handles every page that is switched on.
- **GitHub Actions** is the "night shift": small jobs that post, pull stats and learn, on a timer.
- **The laptop** is optional. It adds a deeper Instagram scout because it can use a logged-in browser.
- **You** only approve or reject.

## Words you'll see

| Word | What it means here |
|---|---|
| **Repo** (repository) | The project folder on GitHub. |
| **Niche pack** | One page's settings folder: `niches/<page-name>/`. |
| **Slug** | The short folder name of a page, like `kids-body-club`. Lowercase, dashes, no spaces. |
| **Episode** | One reel's script and settings (a `.json` file in `niches/<page>/episodes/`). |
| **Pull request (PR)** | A "please approve this change" request. Each daily reel arrives as one. |
| **Merge** | Accepting a PR. For a reel PR, merging = **approve this reel to post**. |
| **Close** | Rejecting a PR. Leave a one-line reason; tomorrow's writer reads it. |
| **Render preview** | A check on each reel's PR. GitHub builds the video there; its Summary page has the download. |
| **GitHub Actions** | Jobs that run on a timer inside GitHub (posting, stats). |
| **Secret** | A password stored safely in GitHub settings (like the Instagram token). Nobody can read it back, not even admins. |
| **Template / format** | The style of a reel: `story_2d` (2D explainer), `age_chart`, `quiz`, `myth_fact`, `swap_cards`, `list_cards`. |
| **Outlier** | A reel with many more views than that account usually gets. The best signal of a hook that works. |

## The rules the robot follows on every page

These live in `engine/rules/` and are checked automatically. A reel that breaks one won't build.

- Every fact has a source link and an exact quote, and the source is shown on screen.
- No medical claims ("cures", "guaranteed", "miracle"), no fake expert endorsements.
- No talk about children's weight or looks; no shaming parents.
- No real children's photos or names.
- Under 40 seconds, always.
- Brand connections are disclosed when a brand is promoted (ASCI rules in India).
- Each page must look and sound different from the others (Instagram demotes copycat accounts).

## Next

- Launch a new page: [NEW_PAGE.md](NEW_PAGE.md)
- Approve from your phone: [../ops/PHONE.md](../ops/PHONE.md)
- What it costs: [COSTS.md](COSTS.md)
- Accounts and passwords setup (page owner): [SETUP.md](SETUP.md)
