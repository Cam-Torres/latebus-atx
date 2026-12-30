"""The official timetable, stored as a small SQLite database for fast lookups.

CapMetro's file holds over a million planned stops. Reading it all is slow on a small
free server, so we do that only when CapMetro publishes a new one, and save it with an
index. After that, finding one trip's stops takes far less than a millisecond.

The Dockerfile runs this file, so the website starts with a timetable already made:
python3 -m latebus.timetable
"""

import csv
import io
import re
import sqlite3
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from latebus.feeds import TIMETABLE_URL

DATA = Path(__file__).parent.parent / "data"
ONE_DAY = 24 * 3600


def seconds_into_day(clock_time):
    """Turn "08:15:00" into seconds. Hours can pass 24, for trips after midnight."""
    hours, minutes, seconds = (int(part) for part in clock_time.split(":"))
    return hours * 3600 + minutes * 60 + seconds


def tidy_route_name(short, long):
    """CapMetro repeats the number in the name: "10-South 1st" becomes "South 1st"."""
    return re.sub(rf"^{re.escape(short)}[\s-]+", "", long)


def _rows(archive, name):
    # utf-8-sig drops an invisible marker that CapMetro puts at the start of some files
    return csv.DictReader(io.TextIOWrapper(archive.open(name), "utf-8-sig"))


def _download(path, etag):
    """Download the timetable and return its label, or None if `etag` is still the newest."""
    headers = {"If-None-Match": etag} if etag else {}
    try:
        with urlopen(Request(TIMETABLE_URL, headers=headers), timeout=60) as response:
            with open(path, "wb") as file:
                while chunk := response.read(1 << 20):
                    file.write(chunk)
            return response.headers.get("ETag") or ""
    except HTTPError as error:
        if error.code == 304:
            return None
        raise


def build(zip_path, database_path):
    """Read the timetable zip and write the database."""
    partial = database_path.with_suffix(".building")
    partial.unlink(missing_ok=True)
    database = sqlite3.connect(partial)
    database.executescript(
        """
        CREATE TABLE planned (
            trip_id TEXT, sequence INTEGER, seconds INTEGER, official INTEGER,
            PRIMARY KEY (trip_id, sequence)
        ) WITHOUT ROWID;
        CREATE TABLE routes (id TEXT PRIMARY KEY, name TEXT);
        CREATE TABLE stops (id TEXT PRIMARY KEY, name TEXT);
        """
    )
    with zipfile.ZipFile(zip_path) as archive:
        database.executemany(
            "INSERT INTO planned VALUES (?, ?, ?, ?)",
            (
                (
                    row["trip_id"],
                    int(row["stop_sequence"]),
                    seconds_into_day(row["arrival_time"]),
                    row["timepoint"] == "1",
                )
                for row in _rows(archive, "stop_times.txt")
            ),
        )
        database.executemany(
            "INSERT INTO routes VALUES (?, ?)",
            (
                (row["route_id"], tidy_route_name(row["route_short_name"], row["route_long_name"]))
                for row in _rows(archive, "routes.txt")
            ),
        )
        database.executemany(
            "INSERT INTO stops VALUES (?, ?)",
            ((row["stop_id"], row["stop_name"]) for row in _rows(archive, "stops.txt")),
        )
    database.commit()
    database.close()
    partial.replace(database_path)


class Timetable:
    def __init__(self, database_path):
        # The server reads this from a background thread, one reader at a time
        self.database = sqlite3.connect(database_path, check_same_thread=False)
        self.routes = dict(self.database.execute("SELECT id, name FROM routes"))
        self.stops = dict(self.database.execute("SELECT id, name FROM stops"))
        self.trips = {}

    def planned_stops(self, trip_id):
        """Return {stop number: (planned seconds into the day, is it an official time?)}."""
        if trip_id not in self.trips:
            rows = self.database.execute(
                "SELECT sequence, seconds, official FROM planned WHERE trip_id = ?", (trip_id,)
            )
            self.trips[trip_id] = {seq: (secs, bool(official)) for seq, secs, official in rows}
        return self.trips[trip_id]


def update():
    """Make sure the saved timetable is CapMetro's newest. Returns where it is."""
    DATA.mkdir(exist_ok=True)
    zip_path, database_path = DATA / "gtfs.zip", DATA / "timetable.db"
    etag_path = DATA / "timetable.etag"
    have_one = database_path.exists() and etag_path.exists()
    try:
        etag = _download(zip_path, etag_path.read_text() if have_one else None)
        if etag is not None:
            build(zip_path, database_path)
            etag_path.write_text(etag)  # last, so a build that fails is tried again
    except Exception as error:  # any problem: a slightly old timetable is better than no site
        if not have_one:
            raise
        print(f"Timetable check failed, using the saved one: {type(error).__name__}", flush=True)
    finally:
        zip_path.unlink(missing_ok=True)
    return database_path


def load():
    return Timetable(update())


if __name__ == "__main__":
    update()
