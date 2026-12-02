// The official @perplexity-ai/perplexity_ai SDK on SpecStream: only baseURL and the key change.
//   npm install && SPECSTREAM_API_KEY=... node node/sdkExample.mjs "best crm for dental clinics"
import Perplexity from "@perplexity-ai/perplexity_ai";

const client = new Perplexity({
  apiKey: process.env.SPECSTREAM_API_KEY,
  baseURL: "https://api.specstream.ai/perplexity", // was https://api.perplexity.ai
});
const search = await client.search.create({ query: process.argv.slice(2).join(" ") || "best crm for dental clinics", max_results: 5 });
for (const result of search.results) console.log(result.date ?? "", result.title, result.url);
