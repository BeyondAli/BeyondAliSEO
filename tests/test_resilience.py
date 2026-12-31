"""Regressions for crawls that used to crash or time out."""

import http.server
import importlib.util
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from beyondaliseo import __version__, engine
from beyondaliseo.extract import extract
from beyondaliseo.network import USER_AGENT, Config

SCRIPTS = 60


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        kind = "text/html"
        words = "word " * 100
        if self.path == "/":
            body = f"<title>Home</title><h1>Home</h1><a href=/bad>b</a><a href=/good>g</a>{words}"
        elif self.path in ("/bad", "/good"):
            body = f"<title>{self.path}</title><h1>{self.path}</h1>{words}"
        elif self.path == "/heavy":
            tags = "".join(f"<script src=/js/{i}.js></script>" for i in range(SCRIPTS))
            body = f"<html><title>Heavy</title><body><div id=app></div>{tags}</body></html>"
        elif self.path.startswith("/js/"):
            kind, body = "application/javascript", "window.n = (window.n || 0) + 1;"
            if self.path == f"/js/{SCRIPTS - 1}.js":
                body += (
                    "if (window.n === %d) app.innerHTML = '<h1>Ready</h1>' + 'word '.repeat(200)"
                )
                body %= SCRIPTS
        else:
            kind, body = "text/plain", ""
        self.send_response(200 if body else 404)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())


class ResilienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "run"

    def crawl(self, path, **options):
        crawler = engine.Crawler(Config(self.base + path, allow_private=True, **options), self.out)
        crawler.log = lambda _: None
        try:
            crawler.run()
        finally:
            crawler.close()
        lines = (self.out / "pages.jsonl").read_text(encoding="utf-8").splitlines()
        return {p["url"].removeprefix(self.base): p for p in map(json.loads, lines)}

    def test_unclosed_tags_do_not_crash_and_keep_the_text(self):
        for tag in ("<p>", "<li>", "<div>", "<tr><td>"):
            with self.subTest(tag=tag):
                html = "<body><h1>Top</h1>" + (tag + "hello ") * 3000
                data = extract(html.encode(), "https://example.com/")
                self.assertEqual(data["headings"]["h1"], ["Top"])
                self.assertEqual(data["markdown"].count("hello"), 3000)

    def test_one_unreadable_page_does_not_lose_the_crawl(self):
        real = engine.extract

        def fragile(body, url, *args):
            if url.endswith("/bad"):
                raise RecursionError("too deep")
            return real(body, url, *args)

        with patch.object(engine, "extract", fragile):
            pages = self.crawl("/", delay=0, sitemaps=False)
        self.assertEqual(set(pages), {"/", "/bad", "/good"})
        self.assertIn("page_parse_failed: RecursionError", pages["/bad"]["error"])
        self.assertEqual(pages["/good"]["data"]["title"], "/good")
        issues = json.loads((self.out / "issues.json").read_text())
        self.assertEqual([i["code"] for i in issues if i["url"].endswith("/bad")], ["fetch_failed"])

    def test_agent_name_follows_the_release(self):
        self.assertTrue(USER_AGENT.startswith(f"BeyondAliSEO/{__version__} "))

    @unittest.skipUnless(importlib.util.find_spec("playwright"), "browser support not installed")
    def test_script_heavy_page_renders_with_default_pacing(self):
        page = self.crawl("/heavy", render_mode="browser", sitemaps=False, render_max_requests=100)[
            "/heavy"
        ]
        self.assertEqual(page["rendered"]["error"], "")
        self.assertEqual(page["rendered"]["data"]["headings"]["h1"], ["Ready"])


if __name__ == "__main__":
    unittest.main()
