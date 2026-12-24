"""Prints a summary in the terminal. Run with: python3 -m latebus"""

import time
from collections import Counter

from latebus.board import Board


def main():
    board = Board()
    board.refresh()
    snapshot = board.snapshot()
    buses = snapshot["buses"]

    age = int(time.time()) - snapshot["updated_at"]
    if age > 5 * 60:
        print(f"Warning: the live data is {age // 60} minutes old.\n")

    counts = Counter(bus["status"] for bus in buses)
    print(f"{len(buses)} buses on a route")
    print(f"{counts['late']} late, {counts['on time']} on time, {counts['ahead']} ahead of schedule")

    print("\nLatest buses")
    for bus in sorted(buses, key=lambda b: b["delay_seconds"], reverse=True)[:5]:
        minutes = bus["delay_seconds"] / 60
        print(f"  {minutes:+5.1f} min  {bus['route']} {bus['route_name']}, next stop {bus['next_stop']}")

    print("\nMost delayed routes (middle bus)")
    for route in snapshot["routes"][:5]:
        minutes = route["delay_seconds"] / 60
        print(f"  {minutes:+5.1f} min  {route['route']} {route['name']} ({route['buses']} buses)")


if __name__ == "__main__":
    main()
