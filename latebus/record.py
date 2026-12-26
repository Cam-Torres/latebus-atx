"""Saves one check of every route. GitHub runs this on a schedule:
python3 -m latebus.record
"""

import sys
import time

from latebus import history
from latebus.board import Board

STALE_SECONDS = 10 * 60
TRIES = 3
WAIT_SECONDS = 15


def load_board():
    """Get the live data, trying again because CapMetro's site sometimes drops a download."""
    for tries_left in reversed(range(TRIES)):
        try:
            board = Board()
            board.refresh()
            return board
        except OSError as error:
            if not tries_left:
                raise
            print(f"Download failed, trying again: {type(error).__name__}", flush=True)
            time.sleep(WAIT_SECONDS)


def main():
    database = history.connect()
    if database is None:
        sys.exit("Set DATABASE_URL to the Postgres address first.")
    snapshot = load_board().snapshot()
    age = int(time.time()) - snapshot["updated_at"]
    if age > STALE_SECONDS:
        sys.exit(f"The live data is {age // 60} minutes old, so nothing was saved.")
    with database:
        history.save(database, snapshot)
    print(f"Saved {len(snapshot['routes'])} routes")


if __name__ == "__main__":
    main()
