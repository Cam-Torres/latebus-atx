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

    def save_checks(self, *routes, count=20, days=3):
        """Save `count` checks, shared between the last `days` days."""
        now = int(time.time())
        for n in range(count):
            self.save(now - n % days * 24 * 3600 - n, *routes)

    def save(self, checked_at, *routes):
        rows = [{"route": r, "name": f"Route {r}", "buses": b, "late": l} for r, b, l in routes]
        history.save(self.database, {"updated_at": checked_at, "routes": rows})

    def test_ranks_by_how_often_buses_are_late(self):
        self.save_checks(("1", 20, 3), ("7", 20, 10))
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
        for n in range(20):
            self.save(int(time.time()) - (8 + n) * 24 * 3600, ("1", 50, 50))  # over a week ago
        self.save_checks(("2", 50, 50), count=19)
        self.save_checks(("3", 50, 0))
        self.save_checks(("4", 50, 50), days=2)
        self.assertEqual(history.often_late(self.database), [])


if __name__ == "__main__":
    unittest.main()
