import tempfile
import unittest
import zipfile
from pathlib import Path

from latebus import timetable


class TimetableTest(unittest.TestCase):
    def test_build_and_look_up(self):
        with tempfile.TemporaryDirectory() as folder:
            zip_path, database_path = Path(folder) / "gtfs.zip", Path(folder) / "timetable.db"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr(
                    "stop_times.txt",
                    "\ufefftrip_id,arrival_time,stop_sequence,timepoint\nt1,25:10:00,2,0\nt1,24:59:00,1,1\n",
                )
                archive.writestr("routes.txt", "route_id,route_short_name,route_long_name\n10,10,10-South 1st\n")
                archive.writestr("stops.txt", "stop_id,stop_name\ns1,Main St\n")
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
