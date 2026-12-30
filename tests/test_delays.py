import unittest
from datetime import datetime
from unittest.mock import patch

from latebus.delays import AUSTIN, find_delays, rank_routes, start_of_service_day

DAY = "20261224"
EIGHT_AM = int(datetime(2026, 12, 24, 8, 0, tzinfo=AUSTIN).timestamp())
HOUR = 3600


def make_vehicle(trip_id="t1", current_stop=1):
    vehicle = {"vehicle": {"id": "bus1"}, "position": {"latitude": 30.2, "longitude": -97.7}}
    if trip_id:
        vehicle["trip"] = {"tripId": trip_id}
        vehicle["currentStopSequence"] = current_stop
    return vehicle


def make_update(stops, status="SCHEDULED", trip_id="t1", route="1"):
    return {
        "trip": {"tripId": trip_id, "routeId": route, "startDate": DAY, "scheduleRelationship": status},
        "stopTimeUpdate": stops,
    }


def make_stop(sequence, time=None, status="SCHEDULED"):
    stop = {"stopSequence": sequence, "stopId": f"s{sequence}", "scheduleRelationship": status}
    if time is not None:
        stop["arrival"] = {"time": str(time)}
    return stop


class StartOfServiceDay(unittest.TestCase):
    def test_normal_day(self):
        self.assertEqual(start_of_service_day(DAY) + 8 * HOUR, EIGHT_AM)

    def test_after_midnight_belongs_to_the_day_before(self):
        expected = int(datetime(2026, 12, 25, 1, 10, tzinfo=AUSTIN).timestamp())
        self.assertEqual(start_of_service_day(DAY) + 25 * HOUR + 600, expected)

    def test_day_the_clocks_change(self):
        expected = int(datetime(2027, 3, 14, 8, 0, tzinfo=AUSTIN).timestamp())
        self.assertEqual(start_of_service_day("20270314") + 8 * HOUR, expected)


class FindDelays(unittest.TestCase):
    # Stops 1 and 4 have official times (7:50 and 8:20). Stops 2 and 3 are estimates.
    planned = {
        1: (8 * HOUR - 600, True),
        2: (8 * HOUR, False),
        3: (8 * HOUR + 600, False),
        4: (8 * HOUR + 1200, True),
    }

    def run_one(self, stops, now=EIGHT_AM, current_stop=1, **kwargs):
        vehicles = [make_vehicle(current_stop=current_stop)]
        return find_delays(vehicles, [make_update(stops, **kwargs)], lambda trip: self.planned, now)

    def test_status_limits(self):
        for delay, status in [(300, "on time"), (301, "late"), (0, "on time")]:
            with self.subTest(delay=delay):
                [bus] = self.run_one([make_stop(4, EIGHT_AM + 1200 + delay)])
                self.assertEqual((bus.delay_seconds, bus.status), (delay, status))

    def test_bus_waits_when_early_at_an_official_stop(self):
        [bus] = self.run_one([make_stop(4, EIGHT_AM + 1200 - 240)], current_stop=4)
        self.assertEqual((bus.delay_seconds, bus.status), (0, "on time"))

    def test_ahead_at_a_stop_where_it_will_not_wait(self):
        for early, status in [(60, "on time"), (61, "ahead")]:
            with self.subTest(early=early):
                stops = [make_stop(3, EIGHT_AM + 600 - early), make_stop(4, EIGHT_AM + 1200)]
                [bus] = self.run_one(stops, current_stop=3)
                self.assertEqual(bus.status, status)

    def test_late_is_judged_at_the_next_official_stop(self):
        stops = [make_stop(2, EIGHT_AM + 400), make_stop(4, EIGHT_AM + 1200 + 30)]
        [bus] = self.run_one(stops, current_stop=2)
        self.assertEqual((bus.next_stop_id, bus.delay_seconds), ("s2", 30))

    def test_uses_an_estimated_stop_when_no_official_one_is_left(self):
        [bus] = self.run_one([make_stop(3, EIGHT_AM + 600 + 45)], current_stop=3)
        self.assertEqual(bus.delay_seconds, 45)

    def test_late_leaving_the_first_stop(self):
        first = make_stop(1)
        first["departure"] = {"time": str(EIGHT_AM - 600 + 420)}
        [bus] = self.run_one([first, make_stop(4, EIGHT_AM + 1200)], now=EIGHT_AM - 600)
        self.assertEqual((bus.delay_seconds, bus.status), (420, "late"))

    def test_overdue_bus_counts_as_arriving_now(self):
        # Predicted at 7:50, but at 8:00 the bus still hasn't reached the stop
        [bus] = self.run_one([make_stop(1, EIGHT_AM - 600)], current_stop=1)
        self.assertEqual(bus.delay_seconds, 600)

    def test_ignores_stops_already_passed_even_if_the_prediction_lags(self):
        stops = [make_stop(1, EIGHT_AM + 60), make_stop(4, EIGHT_AM + 1200)]
        [bus] = self.run_one(stops, current_stop=2)
        self.assertEqual((bus.next_stop_id, bus.delay_seconds), ("s4", 0))

    def test_ignores_skipped_stops(self):
        [bus] = self.run_one([make_stop(2, status="SKIPPED"), make_stop(4, EIGHT_AM + 1200)])
        self.assertEqual(bus.next_stop_id, "s4")

    def test_leaves_out_buses_it_cannot_judge(self):
        good = [make_stop(4, EIGHT_AM + 1200)]
        self.assertEqual(self.run_one(good, status="CANCELED"), [])
        self.assertEqual(self.run_one([make_stop(9, EIGHT_AM)]), [])  # not in the timetable
        self.assertEqual(self.run_one([make_stop(1, EIGHT_AM)], current_stop=2), [])  # finished
        parked = [make_vehicle(trip_id=None)]
        self.assertEqual(find_delays(parked, [make_update(good)], lambda trip: self.planned, EIGHT_AM), [])

    def test_one_broken_bus_does_not_stop_the_others(self):
        broken = make_vehicle("t2")
        del broken["position"]
        stops = [make_stop(4, EIGHT_AM + 1200)]
        updates = [make_update(stops), make_update(stops, trip_id="t2"), {}]
        with patch("builtins.print"):
            delays = find_delays([broken, make_vehicle()], updates, lambda trip: self.planned, EIGHT_AM)
        self.assertEqual([bus.trip_id for bus in delays], ["t1"])

    def test_fails_when_every_bus_is_broken(self):
        broken = make_vehicle()
        del broken["position"]
        updates = [make_update([make_stop(4, EIGHT_AM + 1200)])]
        with self.assertRaises(ValueError):
            find_delays([broken], updates, lambda trip: self.planned, EIGHT_AM)


class RankRoutes(unittest.TestCase):
    def test_most_delayed_first_using_the_median(self):
        vehicles, updates = [], []
        for i, (route, delay) in enumerate([("A", 0), ("A", 60), ("A", 6000), ("B", 120)]):
            vehicles.append(make_vehicle(f"trip{i}"))
            updates.append(make_update([make_stop(1, EIGHT_AM + delay)], trip_id=f"trip{i}", route=route))
        timetable = {1: (8 * HOUR, True)}
        ranked = rank_routes(find_delays(vehicles, updates, lambda trip: timetable, EIGHT_AM))
        self.assertEqual(ranked, [("B", 120, [120]), ("A", 60, [0, 60, 6000])])


if __name__ == "__main__":
    unittest.main()
