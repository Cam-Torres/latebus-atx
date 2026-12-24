# State

Updated: 2026-12-24

## Current goal
Version 1 is live. Get history collecting by itself.

## Queue
1. History: read the `history-check` run on GitHub (due 2026-12-25, about 9:00 AM Austin time). If it failed, set up another free trigger. Then delete the `history-check` branch and the `tomorrow-morning` environment.
2. Check that the "Most often late" list appears (needs about 10 hours of checks)
3. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
4. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-24: all 32 tests pass (3 need Postgres and run on GitHub) and the site builds. The AI summary works on the live site. Accuracy: 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

## Known issues
- GitHub hadn't started any automatic `record` run by 4:29 PM on 2026-12-24, almost 3 hours after it was turned on. The run started by hand worked.
- Render's free plan sleeps after 15 minutes without visitors, and takes about a minute to wake.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Read the result of the `history-check` run on GitHub.
