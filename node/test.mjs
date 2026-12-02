// The fetch client and the official SDK against a local stand-in for the route (the Python one, started here).
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { after, before, test } from "node:test";
import { search } from "./perplexitySearch.mjs";

let base;
let child;

before(async () => {
  child = spawn("python3", ["-c", "import sys,time; sys.path.insert(0,'tests'); from fake_perplexity import FakePerplexity; f=FakePerplexity(); print(f.base, flush=True); time.sleep(600)"]);
  base = await new Promise((resolve, reject) => {
    child.stdout.once("data", (line) => resolve(String(line).trim()));
    child.once("error", reject);
  });
});

after(() => child.kill());

test("fetch client: Perplexity's request and reply, null dates kept", async () => {
  const reply = await search("best crm", { max_results: 2 }, { key: "test-key", base });
  assert.deepEqual(reply.results.map((r) => r.url), ["https://example.com/1", "https://example.com/2"]);
  assert.equal(reply.results[1].date, null);
  assert.equal(reply.server_time, null);
});

test("fetch client: busy waited out, one query per call, keys refused", async () => {
  assert.equal((await search("busy node", {}, { key: "test-key", base })).results.length, 3);
  await assert.rejects(search(["a", "b"], {}, { key: "test-key", base }), (e) => e.status === 422);
  await assert.rejects(search("x", {}, { key: "made-up-key", base }), (e) => e.status === 401 && e.body.error.type === "invalid_token");
  assert.deepEqual((await search("nothing", {}, { key: "test-key", base })).results, []);
});

test("official SDK with baseURL", async (t) => {
  let Perplexity;
  try {
    ({ default: Perplexity } = await import("@perplexity-ai/perplexity_ai"));
  } catch {
    t.skip("npm install to test the official SDK");
    return;
  }
  const client = new Perplexity({ apiKey: "test-key", baseURL: base, maxRetries: 1 });
  const found = await client.search.create({ query: "best crm", max_results: 3 });
  assert.equal(found.results.length, 3);
  assert.equal(found.results[2].date, null);
  const refused = new Perplexity({ apiKey: "made-up-key", baseURL: base, maxRetries: 0 });
  await assert.rejects(refused.search.create({ query: "x" }), (e) => e.status === 401);
});
