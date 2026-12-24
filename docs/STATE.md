# State

Updated: 2026-12-24

## Current goal
Add history and an AI summary to the live site.

## Queue
1. Turn on history: add a free Neon database, set `DATABASE_URL` on Render and GitHub, set `COLLECT_HISTORY` to `true`
2. AI summary
3. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
4. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-24: 20 of 20 tests pass and the site builds. Accuracy: 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

## Known issues
- Render's free plan sleeps after 15 minutes without visitors, and takes about a minute to wake.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Create the Neon database.
