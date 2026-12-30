import unittest
from unittest.mock import patch

from latebus import board


class RefreshTest(unittest.TestCase):
    def setUp(self):
        for change in (
            patch.object(board.timetable, "load"),
            patch.object(board.LiveFeed, "refresh"),  # each test sets the feeds itself
        ):
            change.start()
            self.addCleanup(change.stop)
        self.board = board.Board()

    def refresh(self, made_at, result):
        """Refresh with feeds made at this time. `result` is the delays, or an error."""
        self.board.vehicles.made_at = self.board.trips.made_at = made_at
        with patch.object(board, "find_delays", side_effect=[result]) as find_delays:
            self.board.refresh()
        return find_delays.call_count

    def test_only_works_out_delays_when_a_feed_changed(self):
        self.assertEqual(self.refresh(100, []), 1)
        self.assertEqual(self.refresh(100, []), 0)
        self.assertEqual(self.refresh(160, []), 1)

    def test_old_delays_never_get_a_new_time(self):
        self.refresh(100, [])
        with self.assertRaises(ValueError):
            self.refresh(160, ValueError)
        self.assertEqual(self.board.updated_at, 100)
        self.assertEqual(self.refresh(160, []), 1)  # tries again, though the feeds are the same
        self.assertEqual(self.board.updated_at, 160)


if __name__ == "__main__":
    unittest.main()
