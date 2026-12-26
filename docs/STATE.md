# State

Updated: 2026-12-26

## Current goal
Version 1 is live. Collect history twice an hour.

## Queue
1. Set up the timer (`timer/worker.js`) in Cloudflare with a GitHub token, and check that the `record` job starts on time
2. Delete the `history-check` branch and the `tomorrow-morning` environment
3. Check that the "Most often late" list comes back (a route needs 20 checks on 3 different days)
4. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
5. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-26: all 38 tests pass (3 need Postgres and run on GitHub). Starting up takes about 0.2 s of computing, down from 2.5 s. The AI summary works on the live site. Accuracy (2026-12-24): 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

2026-12-26 design check: nine issues found and fixed (route wording, overlapping late buses, popups that went out of date, small map buttons, hidden old-data warning, link previews, route links, bus details without the map). The history job now tries 3 times when a download drops.

## Known issues
- GitHub starts the automatic `record` run only every 3 to 8 hours, not twice an hour as set. All 7 runs so far worked.
- Render's free plan sleeps after 15 minutes without visitors, and Render says waking takes about a minute. Our one test on 2026-12-26 took 13 seconds to show buses.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Set up the timer in Cloudflare.
