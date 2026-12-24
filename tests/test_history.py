import os
import time
import unittest

from latebus import history


@unittest.skipUnless(os.environ.get("TEST_DATABASE_URL"), "needs a test Postgres (GitHub runs this)")
class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.database = history.psycopg.connect(os.environ["TEST_DATABASE_URL"])
        self.addCleanup(self.database.close)
        # A temporary table hides the real one and disappears when the test ends
        self.database.execute(history.CREATE_TABLE.replace("CREATE TABLE", "CREATE TEMP TABLE"))

    def save(self, checked_at, *routes):
        rows = [{"route": r, "name": f"Route {r}", "buses": b, "late": l} for r, b, l in routes]
        history.save(self.database, {"updated_at": checked_at, "routes": rows})

    def test_ranks_by_how_often_buses_are_late(self):
        now = int(time.time())
        self.save(now - 60, ("1", 20, 2), ("7", 20, 10))
        self.save(now, ("1", 20, 4), ("7", 20, 10))
        self.assertEqual(
            history.often_late(self.database),
            [
                {"route": "7", "name": "Route 7", "late_percent": 50},
                {"route": "1", "name": "Route 1", "late_percent": 15},
            ],
        )

    def test_saving_the_same_moment_twice_changes_nothing(self):
        now = int(time.time())
        self.save(now, ("7", 20, 10))
        self.save(now, ("7", 20, 10))
        count = self.database.execute("SELECT count(*) FROM route_checks").fetchone()[0]
        self.assertEqual(count, 1)

    def test_leaves_out_old_rare_and_never_late_routes(self):
        now = int(time.time())
        self.save(now - 8 * 24 * 3600, ("1", 50, 50))  # over a week ago
        self.save(now, ("2", 3, 3), ("3", 50, 0))
        self.assertEqual(history.often_late(self.database), [])


if __name__ == "__main__":
    unittest.main()
