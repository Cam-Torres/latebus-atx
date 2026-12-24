# State

Updated: 2026-12-24

## Current goal
Version 1 live on free hosting.

## Queue
1. Put the site online with Render's free plan
2. Save results over time in Postgres
3. AI summary
4. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
5. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-24: 20 of 20 tests pass and the site builds. Accuracy: 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

## Known issues
- Render's free plan sleeps after 15 minutes without visitors, and takes about a minute to wake.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Merge the free-hosting pull request, then connect the repo on render.com.
