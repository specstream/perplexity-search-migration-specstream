"""Perplexity's Search API on SpecStream with the standard library only.

    from perplexity_search import search
    reply = search("best crm for dental clinics", max_results=5, search_recency_filter="month")
    for r in reply["results"]: print(r["title"], r["url"], r["date"])

Same request and reply as POST https://api.perplexity.ai/search; the base is
https://api.specstream.ai/perplexity and the key is your SpecStream key as a Bearer token.
A busy answer (429 with Retry-After) is waited out and sent again.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("PERPLEXITY_BASE_URL", "https://api.specstream.ai/perplexity").rstrip("/")


class PerplexitySearchError(RuntimeError):
    def __init__(self, status: int, body: dict):
        detail = body.get("error") or body.get("detail") or body
        super().__init__(f"HTTP {status}: {json.dumps(detail)[:300]}")
        self.status, self.body = status, body


def search(query: str | list[str], key: str | None = None, retries: int = 3, **options) -> dict:
    """POST /search. Options are Perplexity's: max_results, search_recency_filter, search_domain_filter,
    search_after_date_filter, country, max_tokens_per_page and the rest."""
    key = key or os.environ.get("SPECSTREAM_API_KEY") or os.environ.get("PERPLEXITY_API_KEY", "")
    body = json.dumps({"query": query, **options}).encode()
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json",
               "User-Agent": "perplexity-search-migration-specstream/1.0"}
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{BASE}/search", data=body, headers=headers), timeout=60) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as error:
            with error:
                raw, wait = error.read(), error.headers.get("Retry-After")
            if error.code in (429, 503) and attempt < retries:
                time.sleep(min(float(wait or 2 ** attempt), 30.0))
                continue
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = {"error": raw[:200].decode("utf-8", "replace")}
            raise PerplexitySearchError(error.code, parsed) from None
    raise AssertionError("unreachable")
