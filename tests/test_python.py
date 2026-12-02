import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "python")]

from fake_perplexity import FakePerplexity  # noqa: E402

import perplexity_search as ps  # noqa: E402


class StdlibClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = FakePerplexity()
        ps.BASE = cls.fake.base

    @classmethod
    def tearDownClass(cls):
        cls.fake.close()

    def setUp(self):
        self.fake.calls.clear()

    def test_same_request_and_reply(self):
        reply = ps.search("best crm", key="test-key", max_results=2, search_recency_filter="month", search_domain_filter=["-reddit.com"])
        self.assertEqual(self.fake.calls[0]["body"], {"query": "best crm", "max_results": 2, "search_recency_filter": "month", "search_domain_filter": ["-reddit.com"]})
        self.assertEqual(self.fake.calls[0]["auth"], "Bearer test-key")
        self.assertEqual([r["url"] for r in reply["results"]], ["https://example.com/1", "https://example.com/2"])
        self.assertEqual(reply["results"][0]["date"], "2026-11-30")
        self.assertIsNone(reply["results"][1]["date"])
        self.assertIsNone(reply["results"][0]["last_updated"])
        self.assertIsNone(reply["server_time"])
        self.assertEqual(reply["specstream"]["price_usd"], 0.001)

    def test_no_results_and_server_time(self):
        reply = ps.search("nothing at all", key="test-key", display_server_time=True)
        self.assertEqual(reply["results"], [])
        self.assertTrue(reply["server_time"])

    def test_one_query_per_call(self):
        self.assertEqual(len(ps.search(["only one"], key="test-key")["results"]), 3)
        with self.assertRaises(ps.PerplexitySearchError) as caught:
            ps.search(["first", "second"], key="test-key")
        self.assertEqual(caught.exception.status, 422)
        self.assertIn("one query per call", str(caught.exception))

    def test_busy_is_waited_out(self):
        self.assertEqual(len(ps.search("busy now", key="test-key")["results"]), 3)
        self.assertEqual(len(self.fake.calls), 2)

    def test_keys_refused(self):
        for key, kind in (("", "missing_api_key"), ("made-up-key", "invalid_token")):
            saved = {k: os.environ.pop(k, None) for k in ("SPECSTREAM_API_KEY", "PERPLEXITY_API_KEY")}
            try:
                with self.assertRaises(ps.PerplexitySearchError) as caught:
                    ps.search("x", key=key)
            finally:
                os.environ.update({k: v for k, v in saved.items() if v})
            self.assertEqual(caught.exception.status, 401)
            self.assertEqual(caught.exception.body["error"]["type"], kind)


class OfficialSdkTest(unittest.TestCase):
    def setUp(self):
        try:
            import perplexity  # noqa: F401
        except ImportError:
            self.skipTest("pip install -r requirements.txt to test the official perplexityai SDK")
        self.fake = FakePerplexity()

    def tearDown(self):
        self.fake.close()

    def test_sdk_with_base_url(self):
        from perplexity import AuthenticationError, Perplexity, UnprocessableEntityError

        client = Perplexity(api_key="test-key", base_url=self.fake.base, max_retries=1)
        search = client.search.create(query="best crm", max_results=3)
        self.assertEqual([r.url for r in search.results], ["https://example.com/1", "https://example.com/2", "https://example.com/3"])
        self.assertIsNone(search.results[2].date)
        self.assertEqual(self.fake.calls[0]["path"], "/perplexity/search")
        busy = client.search.create(query="busy sdk")
        self.assertEqual(len(busy.results), 3)
        with self.assertRaises(UnprocessableEntityError):
            client.search.create(query=["a", "b"])
        with self.assertRaises(AuthenticationError) as caught:
            Perplexity(api_key="made-up-key", base_url=self.fake.base, max_retries=0).search.create(query="x")
        self.assertEqual(caught.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
