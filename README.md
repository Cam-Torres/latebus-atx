# LateBus ATX

Shows which Austin buses are running late right now, using CapMetro's public data.

**See it live: [latebus-atx.onrender.com](https://latebus-atx.onrender.com)** (free hosting, so it can take up to a minute to wake up)

[![Map of Austin with late buses marked in red, next to a list of the most delayed routes](web/public/share.jpg)](https://latebus-atx.onrender.com)

## How it works

CapMetro's live feed says when each bus should leave its next stops, but not whether it is late. LateBus ATX:

1. checks the live bus positions and predicted times every 15 seconds, and only downloads them if they changed
2. finds the same trip and stop in the official timetable, saved in a small indexed database
3. compares the two, and sends the result to a live map
4. asks an AI model to describe the worst delays in plain words, at most every 10 minutes

The AI never works out a delay. It only gets facts the code already calculated, and its answer is thrown away if it contains a number that isn't in those facts.

**Late** means more than 5 minutes behind at the next stop with an official time. **Ahead** means the bus may reach the next stop over a minute early. Buses that reach an official stop early usually wait there, so that doesn't count.

## How accurate is it?

Tested against 14 minutes of real bus movements on 24 December 2026 (166 buses, 1,199 checks). "Right" means it correctly said whether a bus would leave its next official stop more than 5 minutes late.

| | First version | Now |
|---|---|---|
| Right | 88.9% | 90.3% |
| False alarms | 18 | 2 |
| Late buses missed | 115 | 114 |

It still misses many buses that become late after the check, because it relies on CapMetro's predictions. This was one short holiday test, so it needs repeating on a normal weekday.

## Run it

Needs Python 3.10+ and Node.js 22+. The first run downloads a 48 MB timetable.

```bash
pip install -r requirements.txt
cd web && npm install && npm run build && cd ..
python3 -m latebus.server
```

Then open http://localhost:8765. For a quick summary in the terminal, use `python3 -m latebus`.

If you see `CERTIFICATE_VERIFY_FAILED` on a Mac with Homebrew, put `SSL_CERT_FILE=/opt/homebrew/etc/ca-certificates/cert.pem` before `python3`.

## Test it

```bash
python3 -m unittest
```

## Where things are

| File | Job |
|---|---|
| `latebus/feeds.py` | Downloads the live data |
| `latebus/timetable.py` | Stores the timetable for fast lookups |
| `latebus/delays.py` | Decides how late each bus is |
| `latebus/board.py` | Puts it all together |
| `latebus/history.py` | Saves results over time in Postgres (optional) |
| `timer/worker.js` | Starts the history collector twice an hour (optional, runs on Cloudflare) |
| `latebus/summary.py` | Gets and checks the AI summary (optional) |
| `latebus/server.py` | Sends the results to the website |
| `web/src/` | The website (React and TypeScript) |

Outside services, and which keys each one needs: [docs/SERVICES.md](docs/SERVICES.md).

## Credits

Data: [CapMetro on the Texas Open Data Portal](https://data.texas.gov). Map: [OpenFreeMap](https://openfreemap.org), with data from OpenStreetMap. This project isn't affiliated with CapMetro.

## License

The code is free to use under the [MIT License](LICENSE).

Built by Cameron Torres with AI help (Claude Code).
