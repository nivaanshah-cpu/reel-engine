# Writer guide: turning the brief into an episode

You (Claude, in the daily run) write ONE episode JSON per page per day:
`niches/<page>/episodes/<YYYY-MM-DD>-<slug>.json` (date = the day it should post).
Copy the shape of the newest file in that folder. `python -m engine check <file>` must PASS.

**Length: every reel must be under 40 seconds** (all pages, all templates; `engine check` and `engine build` fail
at 40 s). Plan for 30-38 s: 3-5 scenes, short lines.

**Kids Body Club opener:** scene 1 = a big bold Roman-Hindi question (`question` prop, key word in yellow,
`no_caption` on its lines) + an `xray` circle over the kid showing the worker inside. Then numbered chapters,
source tags, bright-sky payoff with the stamp answering the question, Comment VITAMIN. Copy
`niches/kids-body-club/episodes/2026-12-21-dal-par-nimbu-kyun.json`.

**The Parent Project opener:** scene 1 = the family on the dark stage (mummy/papa + a kid, `scale` ~0.78),
a big Roman-Hindi `question` at y ~430 (key words in yellow, `no_caption`), a blue `pill` "UMAR 6-14" on the floor
(y ~1430), lock badge. Chapters are myths ("1 TV PAAS SE") with a red `stamp` verdict ("MYTH"/"FACT"), or a
"<X> BANK" `meter`. Payoff on `sky_bright`, small characters at the edges (`scale` 0.6), 2 numbered pills, lime
stamp, and a blue `cta` "KISI PARENT KO / BHEJIYE" (the page grows by sends, not comment keywords).
Caption in the page's own style: opens "What if ...?", 2-3 short English paragraphs, "In this video, we ...",
"Aaj ki 2 cheezein", [bracketed keywords], 5 CamelCase hashtags. Respect `mix` in its niche.yaml: height-led (~5
growth reels a week), always honest (estimates with ranges, myth-busts, what parents control; never "taller"
promises). Copy `niches/the-parent-project/episodes/2026-12-22-bachche-ki-height-kitni-hogi.json`.

## Order of work
1. Read `python -m engine plan --niche <page>` (scout outliers, learnings, topic candidates, hook style).
2. Pick one topic. Prefer a scout outlier topic that parents (not teens) engaged with; else a candidate.
   Copy the **mechanic** of what's working (hook shape, chart type, CTA), never the content, wording or visuals.
3. Find the source FIRST. Open it (WebFetch) and copy a verbatim `quote`. Only numbers that are in the
   source go on screen. Preferred sources: ICMR-NIN, IAP, WHO, AAP, AASM, NHS, peer-reviewed papers.
   No source = no number. Arithmetic you derive (e.g. bedtime = wake time minus hours) must be explained in
   `facts[].claim`.
4. Write the hook (<= 2 lines, <= 26 chars each, spoken in <= 3.5 s). Name the parent's moment or the
   child's age in the first line. Use the hook style from the brief unless it clearly doesn't fit.
5. Chart: 2-5 rows, 3 short cells each. The last column is the takeaway (shown in the accent colour).
6. One practical tip beat max. Then the outro: save + "comment your child's age" (a parent-only signal).
7. Voice lines: write numbers as spoken Hindi words, and keep the on-screen form with the hint syntax
   `[8:30 तक](साढ़े आठ बजे तक)` — captions show the left part, the voice reads the right part.
8. `visual.queries`: 4-6 English stock-search phrases for footage that fits each beat. Objects, rooms,
   hands, food, parent POV, silhouettes. **No children's faces.**
9. `features`: fill topic_cluster, hook_style, angle (calculator / myth / checklist / comparison), so the
   learner can tell what worked.
10. Caption: first line repeats the hook as a question, then the chart as text (people screenshot/save),
    then the CTA. 3-5 hashtags from `hashtags_pool` + 1 topic tag.

## Voice and tone
Warm, plain Hindi as spoken in Indian metros (Hinglish words are fine: टाइम, स्क्रीन, टिफिन). Parent to
parent, never preachy. No fear, no shame, no "you are doing it wrong". Respect the claim rules in
`engine/rules/*.yaml` (Kazoom-linked pages: never imply height, smarter, sleep, sugar-free, cure).

## Don't
- Height / weight / looks topics (they pull teens, see scouting notes), except on pages whose niche.yaml `mix`
  makes height a pillar (The Parent Project): there, honest height science only.
- Real children's photos or names. Competitor brand names. Unsourced stats. Kazoom product mentions
  (until launch, and then only with on-screen disclosure + allowed claims word for word).
- Re-use an opening from "Don't repeat these openings" in the brief.

## age_chart_2d (2D family version of the by-age chart)
Same chart rules as above, plus a tiny cartoon scene, all drawn in code (engine/visuals/toon2d.py):
- `scene`: `bg` (living_room_evening, living_room_night, dining_table, kitchen_evening, bedroom_night,
  balcony_night, school_gate), `presenter` (mummy or papa: reads the chart to camera), `kid` (pari, chhotu,
  or null), optional `kid_pose`/`presenter_pose` (idle talking happy surprised thinking pointing waving
  arms_crossed shrug facepalm hands_on_hips).
- `cold_open`: 0-1 line (max 2) that sets up the everyday moment in the kid's or parent's words, shown as a
  speech bubble, e.g. Pari: "बस एक और वीडियो, मम्मी!". Keep it under ~2 s so the hook lands by 3-4 s.
- The kid is a cartoon, never a real child; never give the kid a body/looks/height line.
- `visual.queries` is not needed (no stock footage).
- Rows: keep the first two cells to 1-3 words; the 3rd column is a short "याद रखें" note (max ~22 chars).
