# Writer guide: turning the brief into an episode

You (Claude, in the daily run) write ONE episode JSON per page per day:
`niches/<page>/episodes/<YYYY-MM-DD>-<slug>.json` (date = the day it should post).
Copy the shape of the newest file in that folder. `python -m engine check <file>` must PASS.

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
- Height / weight / looks topics (they pull teens, see scouting notes).
- Real children's photos or names. Competitor brand names. Unsourced stats. Kazoom product mentions
  (until launch, and then only with on-screen disclosure + allowed claims word for word).
- Re-use an opening from "Don't repeat these openings" in the brief.
