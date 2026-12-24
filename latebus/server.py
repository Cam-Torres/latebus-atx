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

from latebus.board import Board

# On your own computer only you can open the site. A host sets these to open it to everyone.
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8765))
REFRESH_SECONDS = 15
SITE = Path(__file__).parent.parent / "web" / "dist"


class Answer:
    """The latest bus list, already turned into compressed JSON."""

    def __init__(self):
        self.body = None

    def keep_fresh(self):
        board = None
        while True:
            started = time.time()
            try:
                board = board or Board()
                board.refresh()
                self.body = gzip.compress(json.dumps(board.snapshot()).encode())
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
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        # Vite puts a code in each file name that changes with the content, so
        # browsers can safely keep these files instead of downloading them again
        if self.path.startswith("/assets/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)  # don't show visitors a list of files

    def log_message(self, *args):
        pass  # don't keep a record of visitors


def main():
    answer = Answer()
    threading.Thread(target=answer.keep_fresh, daemon=True).start()
    print(f"LateBus ATX is running on port {PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), partial(Handler, answer=answer)).serve_forever()


if __name__ == "__main__":
    main()
