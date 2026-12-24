"""Asks an AI model (Cloudflare Workers AI) to describe the delays in plain words.

The AI never does math. It gets facts the code already worked out, and its answer
is thrown away if it contains a number that isn't in those facts.
"""

import json
import os
import re
import time
from collections import defaultdict
from urllib.request import Request, urlopen

API = "https://api.cloudflare.com/client/v4"
MODEL = "@cf/google/gemma-4-26b-a4b-it"
MAX_DATA_AGE = 10 * 60  # don't describe old data as if it were happening now
MAX_LENGTH = 400
RULES = (
    "You write a short update for people waiting for a bus in Austin, Texas. "
    "Use only the facts you are given. Write one or two plain sentences, 45 words at most. "
    "Write every number as digits, exactly as given. Do not add, compare or estimate numbers. "
    "Do not guess why buses are late or give advice. No greeting, markdown or emoji. "
    "A delay belongs to one bus, not to its whole route: write 'A bus on route 7 is 16 minutes "
    "behind', never 'Route 7 is 16 minutes behind'."
)
NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozens?|half|twice|percent)\b",
    re.IGNORECASE,
)


class NoSummary(Exception):
    """Why there's no summary. We write these messages, so they're safe to log."""


def setting(name):
    """Pasted settings often end with an invisible line break, which would break the request."""
    return os.environ.get(name, "").strip()


def is_set_up():
    return bool(setting("CLOUDFLARE_ACCOUNT_ID") and setting("CLOUDFLARE_API_TOKEN"))


def find_facts(snapshot):
    """The details worth mentioning, as short sentences.

    The page's headline already shows how many buses are late, so that's left out.
    """
    late = [bus for bus in snapshot["buses"] if bus["status"] == "late"]
    if not late:
        return []

    worst = max(late, key=lambda bus: bus["delay_seconds"])
    facts = [
        f"The most delayed bus in the city is one bus on route {worst['route']} "
        f"({worst['route_name']}). That bus is {round(worst['delay_seconds'] / 60)} minutes behind."
    ]
    by_route = defaultdict(int)
    for bus in late:
        by_route[bus["route"], bus["route_name"]] += 1
    (route, name), count = max(by_route.items(), key=lambda item: item[1])
    if count > 1:
        facts.append(f"Route {route} ({name}) has the most late buses: {count}.")
    return facts


def check(text, facts):
    """Return the text if it's safe to show. Otherwise raise an error."""
    text = " ".join((text or "").split())
    if not text:
        raise NoSummary("the AI's answer was empty")
    if len(text) > MAX_LENGTH:
        raise NoSummary(f"the AI's answer was too long: {len(text)} characters")
    allowed = set(re.findall(r"\d+", " ".join(facts)))
    if not set(re.findall(r"\d+", text)) <= allowed or NUMBER_WORDS.search(text):
        raise NoSummary(f"the AI used a number we didn't give it: {text}")
    return text


def ask(facts):
    account = setting("CLOUDFLARE_ACCOUNT_ID")
    request = Request(
        f"{API}/accounts/{account}/ai/run/{MODEL}",
        data=json.dumps(
            {
                "messages": [
                    {"role": "system", "content": RULES},
                    {"role": "user", "content": "\n".join(facts)},
                ],
                "max_completion_tokens": 300,
                # thinking first is slow and can use up the limit before any answer is written
                "chat_template_kwargs": {"enable_thinking": False},
                "temperature": 0.3,
            }
        ).encode(),
        headers={
            "Authorization": f"Bearer {setting('CLOUDFLARE_API_TOKEN')}",
            "Content-Type": "application/json",
            "User-Agent": "latebus-atx",
        },
    )
    with urlopen(request, timeout=45) as response:
        return json.load(response)["result"]["choices"][0]["message"]["content"]


def write_summary(snapshot):
    """One checked summary and the time of its data, or None if no bus is late."""
    if time.time() - snapshot["updated_at"] > MAX_DATA_AGE:
        raise NoSummary("the bus data is too old")
    facts = find_facts(snapshot)
    if not facts:
        return None
    return {"text": check(ask(facts), facts), "data_from": snapshot["updated_at"]}
