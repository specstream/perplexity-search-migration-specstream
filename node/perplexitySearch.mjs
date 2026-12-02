// Perplexity's Search API on SpecStream with fetch only (Node 18 and later).
// Same request and reply as POST https://api.perplexity.ai/search; a busy answer (429) is waited out once.
export const BASE = process.env.PERPLEXITY_BASE_URL ?? "https://api.specstream.ai/perplexity";

export async function search(query, options = {}, { key = process.env.SPECSTREAM_API_KEY, base = BASE } = {}) {
  for (let attempt = 0; ; attempt++) {
    const reply = await fetch(`${base}/search`, {
      method: "POST",
      headers: { Authorization: `Bearer ${key ?? ""}`, "Content-Type": "application/json" },
      body: JSON.stringify({ query, ...options }),
    });
    const body = await reply.json().catch(() => ({}));
    if (reply.ok) return body;
    if (reply.status === 429 && attempt < 2) {
      await new Promise((resolve) => setTimeout(resolve, Math.min(Number(reply.headers.get("Retry-After") ?? 1), 30) * 1000));
      continue;
    }
    const error = new Error(`HTTP ${reply.status}: ${JSON.stringify(body.error ?? body.detail ?? body).slice(0, 300)}`);
    error.status = reply.status;
    error.body = body;
    throw error;
  }
}
