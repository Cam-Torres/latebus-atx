# LateBus ATX

A live tracker of late buses in Austin. A portfolio project by Cameron Torres.

## Stack
- Python backend: standard library plus psycopg for Postgres (SQLite holds the timetable)
- React + TypeScript site in `web/`, built with Vite, map by MapLibre with free OpenFreeMap tiles
- Live at https://latebus-atx.onrender.com (Render free plan, deploys from `main`)
- Postgres history on Neon (optional, needs `DATABASE_URL`), filled by `.github/workflows/record.yml`
- AI summary (optional, needs `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`): Cloudflare Workers AI
- Everything must run on free plans.

## Hard rules
- No secrets in git
- Ask before anything destructive, before installing anything and before making the repo public
- One feature branch per task; never force-push; never commit straight to main
- Never turn off certificate checks to get around a download error
- The AI only describes numbers the code worked out; it never calculates delays

## Commands
- Run: `SSL_CERT_FILE=/opt/homebrew/etc/ca-certificates/cert.pem python3 -m latebus`
- Site: `cd web && npm run build`, then `SSL_CERT_FILE=/opt/homebrew/etc/ca-certificates/cert.pem python3 -m latebus.server` and open http://localhost:8765
- Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Test: `.venv/bin/python -m unittest` (the Postgres tests only run on GitHub)

## Self-check
Before calling a change done, run the app or site and use the changed part like a user would (`/verify`), fix what's broken, then report what was checked. Tests passing is not enough. Docs-only changes can skip this. For anything in a browser, check phone and desktop widths, links, forms and console errors.

## Pointers
- `docs/STATE.md`: current state
- `docs/DECISIONS.md`: why things are the way they are
- `PRODUCT.md`: who it's for and what matters
- `docs/SECURITY.md`: what to protect
- `docs/SERVICES.md`: every outside service and which keys it uses (names only)
- `DESIGN.md`: the look, once it exists
