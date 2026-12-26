# Decisions

Append-only: add new lines, never change old ones. Format: `YYYY-MM-DD — decision — why`

2026-12-24 — Austin only — its live data is public and needs no key; no public live feed was found for Dallas
2026-12-24 — Python backend, React + TypeScript site, Postgres — widely used, well documented, and a good fit for a small live-data app
2026-12-24 — Everything must run on free plans — this is a personal project with no budget
2026-12-24 — Late means more than 5 minutes behind, early means more than 1 minute ahead — simple limits, easy to change in `latebus/delays.py`
2026-12-24 — Rank routes by the median delay — one very late bus shouldn't make a whole route look bad
2026-12-24 — Judge lateness at the next stop with an official time (16% of stops) — the times in between are estimates
2026-12-24 — "Early" became "ahead", judged at the next stop and never at official stops — in our recording, most buses that reached an official stop early waited there
2026-12-24 — Use departure times before arrival times — a route's first stop has no arrival time, so buses stuck there were never flagged
2026-12-24 — Keep the timetable in SQLite, rebuilt daily — it needs no server and makes lookups almost instant
2026-12-24 — MapLibre with OpenFreeMap — free, with no key or account
2026-12-24 — Host on Render's free plan with Docker — no free option we found stays awake without a card, and Docker makes it easy to move
2026-12-24 — GitHub collects history twice an hour — Render's free plan sleeps, and a slower pace lets a free database sleep too
2026-12-24 — Store one row per route per check, not per bus — small enough for a free database, and enough to rank routes
2026-12-24 — Cloudflare Workers AI writes the summary — it has a free daily allowance, and one summary every 10 minutes for all visitors stays well inside it
2026-12-24 — Throw away an AI answer with a number we didn't give it — a missing summary is better than a wrong one
2026-12-26 — Pack a finished timetable into the Docker image, and rebuild it only when CapMetro's file changes (replaces the daily rebuild) — making it on Render's small free server kept visitors waiting after every wake-up
2026-12-26 — A Cloudflare timer starts the GitHub history job — GitHub's own schedule ran every 3 to 8 hours instead of twice an hour
2026-12-26 — Don't keep the Render site awake with regular visits — it would download live data all day, and Render may suspend free sites with heavy traffic
2026-12-26 — A route needs 20 checks on 3 different days to be listed as often late — counting buses let a route qualify after a few checks
