import io
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from latebus import timetable


def small_zip(stop="Main St"):
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(
            "stop_times.txt",
            "\ufefftrip_id,arrival_time,stop_sequence,timepoint\nt1,25:10:00,2,0\nt1,24:59:00,1,1\n",
        )
        archive.writestr("routes.txt", "route_id,route_short_name,route_long_name\n10,10,10-South 1st\n")
        archive.writestr("stops.txt", f"stop_id,stop_name\ns1,{stop}\n")
    return file.getvalue()


class UpdateTest(unittest.TestCase):
    """Uses a stand-in for CapMetro's site that labels each version of the file."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.etag, self.zip, self.sent = '"v1"', small_zip(), []
        test = self

        class CapMetro(BaseHTTPRequestHandler):
            def do_GET(self):
                same = self.headers["If-None-Match"] == test.etag
                status = 500 if test.etag == "down" else 304 if same else 200
                test.sent.append(status)
                self.send_response(status)
                self.send_header("ETag", test.etag)
                self.end_headers()
                if status == 200:
                    self.wfile.write(test.zip)

            def log_message(self, *args):
                pass

        web = HTTPServer(("127.0.0.1", 0), CapMetro)
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)
        for name, value in {
            "DATA": Path(folder.name) / "data",
            "TIMETABLE_URL": f"http://127.0.0.1:{web.server_port}",
        }.items():
            change = patch.object(timetable, name, value)
            change.start()
            self.addCleanup(change.stop)

    def stops(self):
        table = timetable.load()
        table.database.close()
        return table.stops

    def test_only_rebuilds_when_the_file_changes(self):
        with patch.object(timetable, "build", wraps=timetable.build) as build:
            self.stops()
            self.stops()
            self.assertEqual((self.sent, build.call_count), ([200, 304], 1))
            self.etag, self.zip = '"v2"', small_zip("New St")
            self.assertEqual(self.stops(), {"s1": "New St"})

    def test_keeps_the_saved_one_when_capmetro_is_down(self):
        self.stops()
        self.etag = "down"
        with patch("builtins.print"):
            self.assertEqual(self.stops(), {"s1": "Main St"})

    def test_keeps_the_saved_one_when_the_new_one_is_damaged(self):
        self.stops()
        whole = small_zip("New St")
        self.etag, self.zip = '"v2"', whole[: len(whole) // 2]
        with patch("builtins.print"):
            self.assertEqual(self.stops(), {"s1": "Main St"})
        self.zip = whole
        self.assertEqual(self.stops(), {"s1": "New St"})  # the next check gets the new one

    def test_fails_when_there_is_nothing_saved(self):
        self.etag = "down"
        with self.assertRaises(OSError):
            timetable.load()


class TimetableTest(unittest.TestCase):
    def test_build_and_look_up(self):
        with tempfile.TemporaryDirectory() as folder:
            zip_path, database_path = Path(folder) / "gtfs.zip", Path(folder) / "timetable.db"
            zip_path.write_bytes(small_zip())
            timetable.build(zip_path, database_path)
            table = timetable.Timetable(database_path)
            self.assertEqual(table.planned_stops("t1"), {1: (89940, True), 2: (90600, False)})
            self.assertEqual(table.planned_stops("missing"), {})
            self.assertEqual((table.routes, table.stops), ({"10": "South 1st"}, {"s1": "Main St"}))
            table.database.close()

    def test_route_names_drop_the_repeated_number(self):
        self.assertEqual(timetable.tidy_route_name("335", "335 35th/38th"), "35th/38th")
        self.assertEqual(timetable.tidy_route_name("1", "10-South 1st"), "10-South 1st")


if __name__ == "__main__":
    unittest.main()
