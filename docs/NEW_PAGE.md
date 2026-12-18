# Add a page (no code changes)

1. `cp -r niches/_template niches/<slug>` and fill every TODO in `niche.yaml`:
   audience (and who it must NOT attract), promise, its own palette + fonts + voice (pages must not look alike).
2. `watch.yaml`: 5-10 accounts that already win with this audience, hashtags, Hindi/English search terms.
3. `topics.yaml`: 10+ evergreen ideas with a source in mind. The planner uses them when scouting is thin.
4. Optional `rules.yaml`: extra banned/warn patterns for this niche (same shape as `engine/rules/global.yaml`).
5. Write or let the daily run write the first episode, then `python -m engine build ... --stills` and look.
6. Create the account + secrets (docs/SETUP.md, "Instagram posting"), then set `enabled: true`.

A new template (format) is the only thing that needs code: add `engine/templates/<name>.py` with the
functions listed in `engine/templates/__init__.py`, register it, and list it under `templates:` in niche.yaml.
Everything learned per template carries across pages (`features.template` in the learner).
