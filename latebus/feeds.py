"""Gets CapMetro's live feeds."""

import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "https://data.texas.gov/download"
VEHICLES_URL = f"{BASE}/cuc7-ywmd/text%2Fplain"
TRIPS_URL = f"{BASE}/mqtr-wwpy/text%2Fplain"
TIMETABLE_URL = f"{BASE}/r4v4-vz24/application%2Fx-zip-compressed"


class LiveFeed:
    """One live feed. Only downloads it again when it has changed.

    The server gives each version of the file a label, called an ETag. We send the
    label back next time, and it answers "304 Not Modified" if nothing is new.
    """

    def __init__(self, url, key):
        self.url = url
        self.key = key
        self.etag = None
        self.made_at = 0
        self.records = []

    def refresh(self):
        """Get the newest version. Returns True if anything changed."""
        headers = {"If-None-Match": self.etag} if self.etag else {}
        try:
            with urlopen(Request(self.url, headers=headers), timeout=30) as response:
                feed = json.load(response)
                etag = response.headers.get("ETag")
        except HTTPError as error:
            if error.code == 304:
                return False
            raise
        self.made_at = int(feed["header"]["timestamp"])
        self.records = [e[self.key] for e in feed.get("entity", []) if self.key in e]
        self.etag = etag
        return True
