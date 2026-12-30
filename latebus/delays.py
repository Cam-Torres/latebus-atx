"""The core logic: how late is each bus?

Nothing here touches the internet or the disk, so it is easy to test.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from statistics import median
from zoneinfo import ZoneInfo

AUSTIN = ZoneInfo("America/Chicago")
LATE_SECONDS = 5 * 60  # more than 5 minutes behind counts as late
AHEAD_SECONDS = -60  # more than 1 minute early counts as ahead


@dataclass
class BusDelay:
    vehicle_id: str
    trip_id: str
    route_id: str
    next_stop_id: str
    delay_seconds: int
    latitude: float
    longitude: float

    @property
    def status(self):
        if self.delay_seconds > LATE_SECONDS:
            return "late"
        if self.delay_seconds < AHEAD_SECONDS:
            return "ahead"
        return "on time"


def start_of_service_day(service_date):
    """The Unix timestamp (seconds since 1970) that a day's timetable counts from.

    The GTFS standard counts from "noon minus 12 hours" instead of midnight, so the
    days when the clocks change don't shift every bus by an hour.
    """
    noon = datetime.strptime(service_date, "%Y%m%d").replace(hour=12, tzinfo=AUSTIN)
    return int(noon.timestamp()) - 12 * 3600


def stops_ahead(trip_update, current_stop, now):
    """List (stop, expected time) for every stop the bus still has to leave.

    We use the departure time when there is one, since that's when a rider misses the
    bus. A route's first stop only has a departure time.

    We trust the bus's own position over the prediction. If a predicted time has
    passed but the bus hasn't left yet, the soonest it can leave is now.
    """
    ahead = []
    for stop in trip_update.get("stopTimeUpdate", []):
        time = (stop.get("departure") or stop.get("arrival") or {}).get("time")
        if stop.get("scheduleRelationship") == "SKIPPED" or not time:
            continue
        if stop["stopSequence"] >= current_stop:
            ahead.append((stop, max(int(time), now)))
    return ahead


def judge(ahead, planned, day_start):
    """Turn the stops ahead of a bus into one number: seconds late, or minus if ahead.

    CapMetro sets official times for only some stops, and estimates the ones between.
    - Late is judged at the next official stop, where the planned time can be trusted.
    - Ahead is judged at the very next stop, where a rider could miss the bus. Official
      stops don't count, because a bus that reaches one early waits there.
    """

    def delay_at(item):
        stop, expected = item
        return expected - day_start - planned[stop["stopSequence"]][0]

    def is_official(item):
        return planned[item[0]["stopSequence"]][1]

    next_official = next(filter(is_official, ahead), ahead[0])
    lateness = delay_at(next_official)
    if lateness > LATE_SECONDS:
        return lateness
    if not is_official(ahead[0]) and delay_at(ahead[0]) < AHEAD_SECONDS:
        return delay_at(ahead[0])
    return max(0, lateness)


def find_delay(vehicle, updates, planned_stops, now):
    """Work out one bus's delay, or return None if it isn't on a route right now."""
    trip_id = vehicle.get("trip", {}).get("tripId")
    update = updates.get(trip_id)
    if not update or update["trip"].get("scheduleRelationship") == "CANCELED":
        return None  # parked, or no prediction for this bus

    planned = planned_stops(trip_id)
    ahead = [
        (stop, expected)
        for stop, expected in stops_ahead(update, vehicle.get("currentStopSequence", 0), now)
        if stop["stopSequence"] in planned
    ]
    if not ahead:
        return None  # trip finished, or not in the timetable

    trip = update["trip"]
    return BusDelay(
        vehicle_id=vehicle["vehicle"]["id"],
        trip_id=trip_id,
        route_id=trip["routeId"],
        next_stop_id=ahead[0][0]["stopId"],
        delay_seconds=judge(ahead, planned, start_of_service_day(trip["startDate"])),
        latitude=vehicle["position"]["latitude"],
        longitude=vehicle["position"]["longitude"],
    )


def find_delays(vehicles, trip_updates, planned_stops, now):
    """Work out the delay of every bus that is on a route right now.

    vehicles and trip_updates are lists from the live feeds. planned_stops is a
    function that takes a trip id and returns that trip's timetable, as
    {stop number: (planned seconds into the day, is it an official time?)}.

    A bus with missing or broken details is left out, so it can't stop the others.
    """
    updates = {update.get("trip", {}).get("tripId"): update for update in trip_updates}
    delays = []
    broken = 0
    for vehicle in vehicles:
        try:
            delay = find_delay(vehicle, updates, planned_stops, now)
        except (AttributeError, KeyError, TypeError, ValueError):
            broken += 1
            continue
        if delay:
            delays.append(delay)
    if broken and not delays:
        # The feed itself must have changed. An error keeps the last good data on the site,
        # where an empty list would wrongly say that no buses are running.
        raise ValueError(f"none of the buses could be read ({broken} broken)")
    if broken:
        print(f"Left out {broken} buses with broken details", flush=True)
    return delays


def rank_routes(delays):
    """List routes from most to least delayed, as (route_id, median delay, all delays).

    The median is the middle value, so one very late bus can't skew a whole route.
    """
    by_route = defaultdict(list)
    for bus in delays:
        by_route[bus.route_id].append(bus.delay_seconds)
    ranked = [(route, median(values), values) for route, values in by_route.items()]
    return sorted(ranked, key=lambda row: row[1], reverse=True)
