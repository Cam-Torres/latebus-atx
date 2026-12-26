import gzip
import json
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from latebus import server


class ServerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        site = Path(folder.name)
        (site / "index.html").write_text("home")
        (site / "assets").mkdir()
        (site / "assets" / "app.js").write_text("code")
        site_patch = patch.object(server, "SITE", site)
        site_patch.start()
        self.addCleanup(site_patch.stop)

        self.answer = server.Answer()
        web = ThreadingHTTPServer(("127.0.0.1", 0), partial(server.Handler, answer=self.answer))
        self.url = f"http://127.0.0.1:{web.server_port}"
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)

    def status_of(self, path):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.url + path)
        caught.exception.close()
        return caught.exception.code

    def test_says_try_again_until_the_first_data_arrives(self):
        self.assertEqual(self.status_of("/api/buses"), 503)

    def test_sends_the_bus_list(self):
        self.answer.body = gzip.compress(json.dumps({"buses": []}).encode())
        with urlopen(self.url + "/api/buses") as response:
            self.assertEqual(json.loads(gzip.decompress(response.read())), {"buses": []})
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_browsers_keep_assets_but_not_the_home_page(self):
        with urlopen(self.url + "/assets/app.js") as response:
            self.assertIn("immutable", response.headers["Cache-Control"])
        with urlopen(self.url + "/") as response:
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_browsers_never_keep_a_missing_asset(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.url + "/assets/not-here.js")
        caught.exception.close()
        self.assertEqual(caught.exception.headers["Cache-Control"], "no-store")

    def test_hides_file_lists(self):
        self.assertEqual(self.status_of("/assets/"), 404)


if __name__ == "__main__":
    unittest.main()
