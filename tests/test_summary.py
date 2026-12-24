import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from latebus import server, summary


def bus(route, minutes, status="late"):
    return {"route": route, "route_name": "Duval", "delay_seconds": minutes * 60, "status": status}


SNAPSHOT = {"buses": [bus("7", 16), bus("7", 6), bus("20", 9), bus("20", 0, "on time")]}


class FactsTest(unittest.TestCase):
    def test_the_code_works_out_every_number(self):
        self.assertEqual(
            summary.find_facts(SNAPSHOT),
            [
                "The most delayed bus in the city is one bus on route 7 (Duval). "
                "That bus is 16 minutes behind.",
                "Route 7 (Duval) has the most late buses: 2.",
            ],
        )

    def test_nothing_late(self):
        self.assertEqual(summary.find_facts({"buses": [bus("7", 0, "on time")]}), [])


class CheckTest(unittest.TestCase):
    facts = ["3 of 4 buses are running late."]

    def test_keeps_a_true_answer(self):
        self.assertEqual(summary.check(" 3 of 4 buses\nare late. ", self.facts), "3 of 4 buses are late.")

    def test_rejects_bad_answers(self):
        for text in ["75% of buses are late.", "Five buses are late.", "", None, "late " * 100]:
            with self.subTest(text=text), self.assertRaises(summary.NoSummary):
                summary.check(text, self.facts)


class AskTest(unittest.TestCase):
    """Sends a real request to a stand-in for Cloudflare."""

    def setUp(self):
        seen = self.seen = {}

        class FakeCloudflare(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["path"], seen["key"] = self.path, self.headers["Authorization"]
                seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                message = {"role": "assistant", "content": "A bus on route 7 is 16 minutes behind."}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"result": {"choices": [{"message": message}]}}).encode())

            def log_message(self, *args):
                pass

        web = HTTPServer(("127.0.0.1", 0), FakeCloudflare)
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)
        for change in (
            patch.object(summary, "API", f"http://127.0.0.1:{web.server_port}"),
            patch.dict("os.environ", CLOUDFLARE_ACCOUNT_ID="abc\n", CLOUDFLARE_API_TOKEN=" test-only\n"),
        ):
            change.start()
            self.addCleanup(change.stop)

    def test_sends_the_facts_and_reads_the_answer(self):
        now = int(time.time())
        result = summary.write_summary(SNAPSHOT | {"updated_at": now})
        self.assertEqual(result, {"text": "A bus on route 7 is 16 minutes behind.", "data_from": now})
        self.assertEqual(self.seen["path"], f"/accounts/abc/ai/run/{summary.MODEL}")
        self.assertEqual(self.seen["key"], "Bearer test-only")
        self.assertIn("16 minutes behind", self.seen["body"]["messages"][1]["content"])
        self.assertEqual(self.seen["body"]["chat_template_kwargs"], {"enable_thinking": False})

    def test_no_late_buses_means_no_request(self):
        snapshot = {"buses": [bus("7", 0, "on time")], "updated_at": time.time()}
        self.assertIsNone(summary.write_summary(snapshot))
        self.assertEqual(self.seen, {})

    def test_never_describes_old_data(self):
        with self.assertRaises(summary.NoSummary):
            summary.write_summary(SNAPSHOT | {"updated_at": time.time() - 3600})
        self.assertEqual(self.seen, {})


class LogTest(unittest.TestCase):
    def test_errors_never_print_the_key(self):
        class Stop(Exception):
            pass

        answer = server.Answer()
        answer.snapshot = {}
        error = ValueError("Invalid header value b'Bearer secret-key'")
        with (
            patch.object(summary, "write_summary", side_effect=error),
            patch.object(server.time, "sleep", side_effect=Stop),
            patch("builtins.print") as log,
            self.assertRaises(Stop),
        ):
            answer.keep_summary_fresh()
        self.assertIn("ValueError", str(log.call_args))
        self.assertNotIn("secret-key", str(log.call_args))


class ExpiryTest(unittest.TestCase):
    def test_the_site_drops_an_old_summary(self):
        answer = server.Answer()
        self.assertIsNone(answer.fresh_summary())
        answer.summary = {"text": "hi", "data_from": time.time()}
        self.assertEqual(answer.fresh_summary(), answer.summary)
        answer.summary = {"text": "hi", "data_from": time.time() - 3600}
        self.assertIsNone(answer.fresh_summary())


if __name__ == "__main__":
    unittest.main()
