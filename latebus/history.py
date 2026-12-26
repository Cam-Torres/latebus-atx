"""Saves how late each route is over time, in a Postgres database.

One row is one route at one moment: how many buses it had, and how many were late.
"""

import os

import psycopg

DAYS = 7
# Skip routes we have barely seen, so one bad bus or one bad day can't top the list
MIN_CHECKS = 20
MIN_DAYS = 3

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS route_checks (
    checked_at TIMESTAMPTZ NOT NULL,
    route TEXT NOT NULL,
    name TEXT NOT NULL,
    buses INTEGER NOT NULL,
    late INTEGER NOT NULL,
    PRIMARY KEY (checked_at, route)
)
"""


def connect():
    """Open the database, or return None if this copy of the app doesn't have one."""
    url = os.environ.get("DATABASE_URL")
    return psycopg.connect(url, connect_timeout=15) if url else None


def save(database, snapshot):
    """Store the current numbers. Saving the same moment twice changes nothing."""
    database.execute(CREATE_TABLE)
    with database.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO route_checks (checked_at, route, name, buses, late)
            VALUES (to_timestamp(%s), %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            [
                (snapshot["updated_at"], r["route"], r["name"], r["buses"], r["late"])
                for r in snapshot["routes"]
            ],
        )
    database.commit()


def often_late(database, limit=5):
    """The routes whose buses were late most often in the past week."""
    database.execute(CREATE_TABLE)
    rows = database.execute(
        """
        SELECT route, max(name), round(100.0 * sum(late) / sum(buses))::int AS percent
        FROM route_checks
        WHERE checked_at > now() - make_interval(days => %s)
        GROUP BY route
        HAVING count(*) >= %s AND sum(late) > 0
            AND count(DISTINCT (checked_at AT TIME ZONE 'America/Chicago')::date) >= %s
        ORDER BY percent DESC, route
        LIMIT %s
        """,
        (DAYS, MIN_CHECKS, MIN_DAYS, limit),
    ).fetchall()
    return [{"route": route, "name": name, "late_percent": percent} for route, name, percent in rows]
