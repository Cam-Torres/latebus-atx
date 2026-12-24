"""The official timetable, stored as a small SQLite database for fast lookups.

CapMetro's file holds over a million planned stops. Reading it all takes about a
second, so we do that once a day and save it with an index. After that, finding one
trip's stops takes far less than a millisecond.
"""

import csv
import io
import re
import sqlite3
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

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


def _download(path):
    partial = path.with_suffix(".part")  # a failed download never replaces a good file
    with urlopen(TIMETABLE_URL, timeout=60) as response, open(partial, "wb") as file:
        while chunk := response.read(1 << 20):
            file.write(chunk)
    partial.replace(path)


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


def load():
    """Open the timetable, downloading and indexing a new one if it's over a day old."""
    DATA.mkdir(exist_ok=True)
    zip_path, database_path = DATA / "gtfs.zip", DATA / "timetable.db"
    if not zip_path.exists() or time.time() - zip_path.stat().st_mtime > ONE_DAY:
        _download(zip_path)
    if not database_path.exists() or database_path.stat().st_mtime < zip_path.stat().st_mtime:
        build(zip_path, database_path)
    return Timetable(database_path)
