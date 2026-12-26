"""The website's server. Run with: python3 -m latebus.server

One background thread updates the bus list every 15 seconds. Visitors all get the
same ready-made answer, so 1,000 visitors cost CapMetro no more than one.
"""

import gzip
import json
import os
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from latebus import summary
from latebus.board import Board

# On your own computer only you can open the site. A host sets these to open it to everyone.
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8765))
REFRESH_SECONDS = 15
HISTORY_SECONDS = 60 * 60  # reading rarely lets the free database sleep
SUMMARY_SECONDS = 10 * 60  # one AI summary for everyone keeps this inside the free allowance
SITE = Path(__file__).parent.parent / "web" / "dist"


def read_history():
    """The routes most often late this week, or nothing if there is no database."""
    if not os.environ.get("DATABASE_URL"):
        return []
    from latebus import history  # only needs the Postgres package when there is a database

    with history.connect() as database:
        return history.often_late(database)


class Answer:
    """The latest bus list, already turned into compressed JSON."""

    def __init__(self):
        self.body = None
        self.often_late = []
        self.history_due = 0
        self.snapshot = None
        self.summary = None

    def refresh_history(self):
        if time.time() < self.history_due:
            return
        self.history_due = time.time() + HISTORY_SECONDS
        try:
            self.often_late = read_history()
        except Exception as error:  # the live map matters more than the history
            print(f"History failed: {type(error).__name__}", flush=True)

    def fresh_summary(self):
        if self.summary and time.time() - self.summary["data_from"] < 2 * SUMMARY_SECONDS:
            return self.summary
        return None

    def keep_summary_fresh(self):
        """Runs in its own thread, so a slow AI answer never holds up the map."""
        while True:
            if self.snapshot is None:
                time.sleep(1)
                continue
            try:
                self.summary = summary.write_summary(self.snapshot)
            except summary.NoSummary as reason:
                print(f"No summary: {reason}", flush=True)
            except Exception as error:  # the site works fine without a summary
                # never print the message: it can contain the secret key
                print(f"Summary failed: {type(error).__name__} {getattr(error, 'code', '')}", flush=True)
            time.sleep(SUMMARY_SECONDS)

    def keep_fresh(self):
        board = None
        while True:
            started = time.time()
            try:
                board = board or Board()
                board.refresh()
                self.snapshot = board.snapshot()
                answer = self.snapshot | {
                    "often_late": self.often_late,
                    "summary": self.fresh_summary(),
                }
                self.body = gzip.compress(json.dumps(answer).encode())
                self.refresh_history()  # after the buses, so a slow database never delays them
            except Exception as error:  # a bad download must never stop the updates
                print(f"Update failed, keeping the last good data: {error!r}", flush=True)
            time.sleep(max(1, REFRESH_SECONDS - (time.time() - started)))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, answer, **kwargs):
        self.answer = answer
        super().__init__(*args, directory=SITE, **kwargs)

    def do_GET(self):
        if self.path != "/api/buses":
            return super().do_GET()
        body = self.answer.body
        if body is None:
            return self.send_error(503, "Still loading the first bus data")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_response(self, code, message=None):
        super().send_response(code, message)
        # Vite puts a code in each file name that changes with the content, so browsers can
        # safely keep these files. They must not keep anything else, or visitors would see
        # the old page after an update.
        found = code in (200, 304)
        keep = found and self.path.startswith("/assets/")
        self.send_header("Cache-Control", "public, max-age=31536000, immutable" if keep else "no-store")

    def list_directory(self, path):
        self.send_error(404)  # don't show visitors a list of files

    def log_message(self, *args):
        pass  # don't keep a record of visitors


def main():
    answer = Answer()
    threading.Thread(target=answer.keep_fresh, daemon=True).start()
    if summary.is_set_up():
        threading.Thread(target=answer.keep_summary_fresh, daemon=True).start()
    print(f"LateBus ATX is running on port {PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), partial(Handler, answer=answer)).serve_forever()


if __name__ == "__main__":
    main()
