"""The paid add-on must never spend by accident, leak credentials or relabel dummy data."""

import csv
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from beyondaliseo import seodata
from beyondaliseo.cli import main


def answer(result, cost=0.05):
    return {
        "status_code": 20000,
        "cost": cost,
        "tasks": [{"status_code": 20000, "result": result}],
    }


RANKED = answer(
    [
        {
            "total_count": 2,
            "items": [
                {
                    "keyword_data": {"keyword": "=cmd", "keyword_info": {"search_volume": 90}},
                    "ranked_serp_element": {
                        "serp_item": {"rank_group": 4, "url": "https://example.com/a", "etv": 7.5}
                    },
                },
                {"keyword_data": {"keyword": "gap"}, "ranked_serp_element": None},
            ],
        }
    ]
)
KEYS = {"DATAFORSEO_LOGIN": "user@example.com", "DATAFORSEO_PASSWORD": "secret-value"}


class PaidDataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "run"
        self.sent = []

    def send(self, payload):
        def fake(url, task, login, password):
            self.sent.append((url, task))
            return payload

        return fake

    def test_preview_sends_nothing_and_needs_no_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            result = seodata.fetch(
                "keywords", self.out, send=self.send({}), keywords=["Plumber", "plumber "]
            )
        self.assertEqual(result["status"], "preview")
        self.assertEqual(result["would_send"], {"keywords": ["plumber"]})
        self.assertEqual(self.sent, [])
        self.assertFalse(self.out.exists())

    def test_paid_request_is_sent_once_and_saved_without_credentials(self):
        with patch.dict(os.environ, KEYS):
            result = seodata.fetch(
                "rankings",
                self.out,
                confirm_paid=True,
                send=self.send(RANKED),
                target="https://www.example.com/page",
                location="United Kingdom",
            )
        self.assertEqual(len(self.sent), 1)
        url, task = self.sent[0]
        self.assertTrue(url.startswith("https://api.dataforseo.com/v3/"))
        self.assertEqual(task["target"], "example.com")
        self.assertEqual((result["cost_usd"], result["rows"]), (0.05, 2))
        saved = json.loads((self.out / "data.json").read_text())
        self.assertEqual(saved["data"][0]["position"], 4)
        self.assertIsNone(saved["data"][1]["position"])
        with (self.out / "data.csv").open(encoding="utf-8-sig") as stream:
            self.assertEqual(next(csv.DictReader(stream))["keyword"], "'=cmd")
        for path in self.out.iterdir():
            self.assertNotIn("secret-value", path.read_text(encoding="utf-8-sig"))

    def test_sandbox_results_stay_labelled_as_dummy_data(self):
        with patch.dict(os.environ, KEYS):
            result = seodata.fetch(
                "backlinks",
                self.out,
                sandbox=True,
                send=self.send(answer([{"target": "example.com", "backlinks": 5}], 0)),
                target="example.com",
            )
        self.assertTrue(self.sent[0][0].startswith("https://sandbox.dataforseo.com/"))
        self.assertTrue(result["dummy_data"])
        self.assertIn("DUMMY DATA", result["note"])

    def test_provider_error_is_reported_and_the_response_kept(self):
        failure = {
            "status_code": 20000,
            "tasks": [{"status_code": 40200, "status_message": "Payment Required."}],
        }
        with patch.dict(os.environ, KEYS), self.assertRaisesRegex(ValueError, "40200"):
            seodata.fetch(
                "backlinks", self.out, confirm_paid=True, send=self.send(failure), target="a.com"
            )
        self.assertTrue((self.out / "response.json").exists())

    def test_invalid_requests_stop_before_sending(self):
        cases = [
            ("keywords", {"keywords": []}),
            ("keywords", {"keywords": ["x" * 81]}),
            ("rankings", {"target": "", "limit": 10}),
            ("rankings", {"target": "a.com", "limit": 1001}),
            ("backlinks", {"target": "a.com", "location": "United Kingdom"}),
        ]
        for kind, options in cases:
            with self.subTest(kind=kind, options=options), self.assertRaises(ValueError):
                seodata.fetch(kind, self.out, confirm_paid=True, send=self.send(RANKED), **options)
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            seodata.fetch(
                "backlinks", self.out, confirm_paid=True, send=self.send(RANKED), target="a.com"
            )
        self.assertEqual(self.sent, [])

    def test_command_line_previews_by_default(self):
        with patch("beyondaliseo.seodata.request") as request, patch("builtins.print") as output:
            code = main(["data", "backlinks", "--target", "example.com", "--out", str(self.out)])
        self.assertEqual(code, 0)
        request.assert_not_called()
        self.assertIn("preview", output.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
