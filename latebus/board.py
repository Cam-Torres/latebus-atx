"""Keeps an up-to-date list of every bus and how late it is."""

import time
from concurrent.futures import ThreadPoolExecutor

from latebus import timetable
from latebus.delays import LATE_SECONDS, find_delays, rank_routes
from latebus.feeds import TRIPS_URL, VEHICLES_URL, LiveFeed


class Board:
    def __init__(self):
        self.vehicles = LiveFeed(VEHICLES_URL, "vehicle")
        self.trips = LiveFeed(TRIPS_URL, "tripUpdate")
        self.timetable = timetable.load()
        self.timetable_checked = time.time()
        self.delays = []

    def refresh(self):
        """Fetch both feeds at the same time, then work out the delays again."""
        if time.time() - self.timetable_checked > timetable.ONE_DAY:
            self.timetable = timetable.load()
            self.timetable_checked = time.time()
        with ThreadPoolExecutor() as pool:
            changed = list(pool.map(LiveFeed.refresh, [self.vehicles, self.trips]))
        if any(changed):
            self.delays = find_delays(
                self.vehicles.records,
                self.trips.records,
                self.timetable.planned_stops,
                now=self.vehicles.made_at,
            )

    @property
    def updated_at(self):
        """The age of the older feed, so the page never claims to be fresher than it is."""
        return min(self.vehicles.made_at, self.trips.made_at)

    def snapshot(self):
        """Everything the website needs, ready to turn into JSON."""
        routes, stops = self.timetable.routes, self.timetable.stops
        return {
            "updated_at": self.updated_at,
            "buses": [
                {
                    "id": bus.vehicle_id,
                    "route": bus.route_id,
                    "route_name": routes.get(bus.route_id, ""),
                    "next_stop": stops.get(bus.next_stop_id, bus.next_stop_id),
                    "delay_seconds": bus.delay_seconds,
                    "status": bus.status,
                    "lat": bus.latitude,
                    "lon": bus.longitude,
                }
                for bus in self.delays
            ],
            "routes": [
                {
                    "route": route_id,
                    "name": routes.get(route_id, ""),
                    "delay_seconds": round(delay),
                    "buses": len(values),
                    "late": sum(value > LATE_SECONDS for value in values),
                }
                for route_id, delay, values in rank_routes(self.delays)
            ],
        }
