# State

Updated: 2026-12-26

## Current goal
Version 1 is live. Make it quick to open, and collect history more often.

## Queue
1. After the faster start is merged, time how long the live site takes to show buses
2. Decide on a more regular trigger for history, then delete the `history-check` branch and the `tomorrow-morning` environment
3. Check that the "Most often late" list appears (needs 20 checks of a route)
4. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
5. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-26: all 35 tests pass (3 need Postgres and run on GitHub). Starting up takes about 0.2 s of computing, down from 2.5 s. The AI summary works on the live site. Accuracy (2026-12-24): 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

## Known issues
- GitHub starts the automatic `record` run only every 3 to 8 hours, not twice an hour as set. All 7 runs so far worked.
- Render's free plan sleeps after 15 minutes without visitors, and takes about a minute to wake.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Merge the faster start, then time the live site.
