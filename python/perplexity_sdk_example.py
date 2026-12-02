"""The official perplexityai SDK on SpecStream: only base_url and the key change.

    pip install perplexityai
    SPECSTREAM_API_KEY=... python python/perplexity_sdk_example.py "best crm for dental clinics"
"""

import os
import sys

from perplexity import Perplexity

client = Perplexity(
    api_key=os.environ["SPECSTREAM_API_KEY"],
    base_url="https://api.specstream.ai/perplexity",  # was https://api.perplexity.ai
)
search = client.search.create(query=" ".join(sys.argv[1:]) or "best crm for dental clinics", max_results=5)
for result in search.results:
    print(result.date or "", result.title, result.url)
