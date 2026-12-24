"""Saves one check of every route. GitHub runs this on a schedule:
python3 -m latebus.record
"""

import sys
import time

from latebus import history
from latebus.board import Board

STALE_SECONDS = 10 * 60


def main():
    database = history.connect()
    if database is None:
        sys.exit("Set DATABASE_URL to the Postgres address first.")
    board = Board()
    board.refresh()
    snapshot = board.snapshot()
    age = int(time.time()) - snapshot["updated_at"]
    if age > STALE_SECONDS:
        sys.exit(f"The live data is {age // 60} minutes old, so nothing was saved.")
    with database:
        history.save(database, snapshot)
    print(f"Saved {len(snapshot['routes'])} routes")


if __name__ == "__main__":
    main()
