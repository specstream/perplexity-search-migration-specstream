"""Check the live route without a key. Spends nothing: a call with no key, or a made up key, is refused before any search.

    python check_live.py
"""

import json
import urllib.error
import urllib.request

BASE = "https://api.specstream.ai/perplexity"


def call(url, key=None, body=None):
    headers = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "perplexity-migration-check/1.0"}
    if key is not None:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        with error:
            return error.code, json.load(error)


status, about = call(BASE)
assert status == 200 and about["replaces"] == "https://api.perplexity.ai", (status, about)
print(f"{about['base_address']} replaces {about['replaces']}: {', '.join(about['routes'])}, key in the {about['key']}")
for label, key in (("no key", None), ("made up key", "made-up-key")):
    status, reply = call(BASE + "/search", key, {"query": "best crm for dental clinics", "max_results": 5})
    assert status == 401 and reply["error"]["code"] == 401, (status, reply)
    print(f"{label:12} 401 {reply['error']['type']}")
try:
    from perplexity import AuthenticationError, Perplexity
except ImportError:
    print("pip install perplexityai to check the official SDK too")
else:
    try:
        Perplexity(api_key="made-up-key", base_url=BASE, max_retries=0).search.create(query="best crm for dental clinics")
        raise SystemExit("expected a 401")
    except AuthenticationError as error:
        print(f"official SDK  AuthenticationError {error.status_code}, as on Perplexity")
print("The route answers in Perplexity's own shape. Set SPECSTREAM_API_KEY to search.")
