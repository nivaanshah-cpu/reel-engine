# Laptop scout task (Claude desktop app → scheduled task, built-in browser, daily ~08:00 IST)

Look-only. Never like, follow, comment or DM. Never call Instagram's internal JSON endpoints: read what
the page shows. Stop after ~40 reels or 20 minutes.

For page `<page>` (repeat per enabled page; the list of what to watch is `niches/<page>/watch.yaml`):
1. For each account in `accounts`: open `instagram.com/<handle>/reels/`. From the grid, note the view
   counts of the newest ~12 reels and their median. Any reel from the last 14 days with views ≥ 2× the
   median is an **outlier**: open it and record it.
2. For each hashtag / search term: open the search results, open the top 5 reels from the last 14 days.
3. For each recorded reel, fill one item (shape in `engine/scout/schema.py`):
   id (shortcode from the URL), account, url, posted, views, likes, comments, account_median_views,
   hook_text (first on-screen line, as written), format, topic, language,
   audience_signal (read the top 10 comments: parents talking about their kids = parents;
   people giving their own age/height = teens), cta, notes (the mechanic worth copying, in one line).
4. Add 1-3 `trends`: topics or formats showing up across several accounts this week.
5. Save as `inbox/<YYYY-MM-DD>-<page>-browser.json` in the local clone of the reel-engine repo, then
   `git add inbox && git commit -m "scout: <page> <date>" && git push`.
   (If git isn't set up, save the file and attach it in the project thread instead.)
