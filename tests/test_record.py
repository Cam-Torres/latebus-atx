import unittest
from http.client import IncompleteRead
from unittest.mock import patch
from zipfile import BadZipFile

try:
    from latebus import record
except ModuleNotFoundError:  # the Postgres package is optional
    record = None


@unittest.skipUnless(record, "needs the Postgres package")
class LoadBoardTest(unittest.TestCase):
    def setUp(self):
        for change in (patch.object(record, "Board"), patch("time.sleep"), patch("builtins.print")):
            self.addCleanup(change.stop)
            started = change.start()
            self.board = getattr(self, "board", started)

    def test_tries_again_after_a_dropped_download(self):
        for error in (ConnectionResetError, IncompleteRead(b""), BadZipFile):
            with self.subTest(error=error):
                self.board.return_value.refresh.side_effect = [error, None]
                self.assertIs(record.load_board(), self.board.return_value)

    def test_gives_up_in_the_end(self):
        self.board.return_value.refresh.side_effect = ConnectionResetError
        with self.assertRaises(ConnectionResetError):
            record.load_board()
        self.assertEqual(self.board.return_value.refresh.call_count, record.TRIES)


if __name__ == "__main__":
    unittest.main()
