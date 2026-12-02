"""A local stand-in for https://api.specstream.ai/perplexity, answering as the live route does.

* POST /search with a key: Perplexity's reply, with null date, last_updated and server_time where a page states none;
* a query list with more than one item: 422 in FastAPI's {"detail": [...]} shape, as Perplexity refuses a field;
* "busy" in the query: one 429 with Retry-After: 0, then the reply;
* "nothing": no results;
* no key: 401 missing_api_key; "made-up-key": 401 invalid_token, in Perplexity's error shape.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class FakePerplexity:
    def __init__(self):
        self.calls, busy = [], set()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, body, headers=None):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                auth = self.headers.get("Authorization") or ""
                fake.calls.append({"path": self.path, "body": body, "auth": auth})
                if self.path != "/perplexity/search":
                    return self.send(404, {"error": {"message": "Not found", "type": "not_found", "code": 404}})
                if auth in ("", "Bearer "):
                    return self.send(401, {"error": {"message": "Missing API key.", "type": "missing_api_key", "code": 401}})
                if auth == "Bearer made-up-key":
                    return self.send(401, {"error": {"message": "SpecStream didn't accept this API key or token.", "type": "invalid_token", "code": 401}})
                query = body.get("query")
                if isinstance(query, list) and len(query) > 1:
                    return self.send(422, {"detail": [{"loc": ["body"], "msg": "Send one query per call: this route runs one search for each call.", "type": "invalid_request"}]})
                text = query[0] if isinstance(query, list) else str(query)
                if "busy" in text and text not in busy:
                    busy.add(text)
                    return self.send(429, {"error": {"message": "Too many requests.", "type": "rate_limited", "code": 429}}, {"Retry-After": "0"})
                n = int(body.get("max_results") or 10)
                results = [] if "nothing" in text else [
                    {"title": f"Result {i}", "url": f"https://example.com/{i}", "snippet": f"Snippet {i}",
                     "date": "2026-11-30" if i == 1 else None, "last_updated": None}
                    for i in range(1, min(n, 3) + 1)
                ]
                self.send(200, {"results": results, "id": "req_1",
                                "server_time": "2026-12-02T08:00:00+00:00" if body.get("display_server_time") else None,
                                "specstream": {"request_id": "req_1", "price_usd": 0.001 if results else 0}})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_port}/perplexity"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
