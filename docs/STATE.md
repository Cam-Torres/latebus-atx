# State

Updated: 2026-12-24

## Current goal
Finish version 1 by turning on the AI summary.

## Queue
1. Turn on the AI summary: set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` on Render, then check the real answers
2. Check that history collects by itself and the "Most often late" list appears (on since 2026-12-24, needs about 10 hours)
3. Run `/verify` and commit the recipe it saves in `.claude/skills/verify/SKILL.md`. If it saves none, write one.
4. Repeat the accuracy test on a normal weekday

## Last test results
2026-12-24: all 31 tests pass (3 need Postgres and run on GitHub) and the site builds. The AI summary is tested against a stand-in, not Cloudflare yet. Accuracy: 90.3% right on 1,199 checks of 166 buses (first version 88.9%), false alarms down from 18 to 2, 114 late buses missed.

## Known issues
- Render's free plan sleeps after 15 minutes without visitors, and takes about a minute to wake.
- Misses many buses that become late after the check. It relies on CapMetro's predictions.
- Some Macs don't trust data.texas.gov's certificate issuer by default. The commands in CLAUDE.md work around it.

## Exact next action
Merge the AI summary pull request, then add the two Cloudflare settings on Render.
