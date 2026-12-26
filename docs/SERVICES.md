# Services

Every outside service this project uses: what it does, where to find it, and which keys it needs.
**This file names keys but never holds them.** Logins belong in a password manager.

Updated: 2026-12-26

## Accounts

All on free plans.

| Service | What it does here | Where to look |
|---|---|---|
| GitHub | Holds the code, tests every change, and runs the history job | [Repository](https://github.com/Cam-Torres/latebus-atx), [job results](https://github.com/Cam-Torres/latebus-atx/actions) |
| Render | Runs the live site, and updates it when `main` changes | [Dashboard](https://dashboard.render.com), service `latebus-atx` |
| Neon | The Postgres database that holds route history | [Console](https://console.neon.tech) |
| Cloudflare Workers AI | Writes the summary sentence | [Dashboard](https://dash.cloudflare.com) |
| Cloudflare Workers | A timer that starts the history job every 30 minutes | Same dashboard, Worker `latebus-timer` |

## No account needed

| Service | What it does here |
|---|---|
| [CapMetro data](https://data.texas.gov) | Live bus positions, predicted times and the timetable |
| [OpenFreeMap](https://openfreemap.org) | The background map |

## Keys

| Name | Lets the project | Saved in | Made in |
|---|---|---|---|
| `DATABASE_URL` | Read and write the history | Render (Environment) and GitHub (Actions secrets) | Neon, under Connect |
| `CLOUDFLARE_ACCOUNT_ID` | Find the right Cloudflare account. An ID, not a password | Render (Environment) | Cloudflare |
| `CLOUDFLARE_API_TOKEN` | Use Workers AI | Render (Environment) | Cloudflare, under API Tokens |
| `GITHUB_TOKEN` | Start the history job. It can only run actions in this repository | Cloudflare (`latebus-timer`, Variables and Secrets) | GitHub, under fine-grained tokens |

GitHub also has a setting that isn't secret: the Actions variable `COLLECT_HISTORY`. Anything other than `true` turns the history job off.

### Replacing a key

1. Make the new key where the table says.
2. Paste it everywhere it is saved. `DATABASE_URL` is in **two** places.
3. Check that it works (next section).
4. Delete the old key.

A new Neon password stops the old `DATABASE_URL` at once, so update both places right away.

`GITHUB_TOKEN` expires. When it does, the timer stops, and only GitHub's slower schedule collects history.

## If something stops working

The live map only needs Render and CapMetro. Everything else is an extra.

| What you see | Look at |
|---|---|
| The site doesn't open after a minute | Render: Events and Logs |
| "Can't reach the bus data" | Render logs, then CapMetro's data site |
| The map background is blank but the list works | OpenFreeMap |
| The summary sentence is missing | Render logs, then the Cloudflare token and daily allowance |
| "Most often late" is missing | GitHub Actions, the `record` job. A route needs 20 checks on 3 different days |
| History runs come hours apart | Cloudflare: the timer's Cron Events, then whether `GITHUB_TOKEN` expired |

## What can't be rebuilt

Everything except the history in Neon can be set up again from this repository. If the history is lost, the site still works, but the list starts over. There is no backup yet.
