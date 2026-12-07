You are improving how findable the entries of a tool catalog are.

The catalog lists MCP servers: tools an AI assistant can call. A retriever matches a user's request against the
text of each entry and must pick the right tool. The retriever is small: BM25 over words plus compact
sentence-embedding models (bge-base, e5-small, MiniLM). It struggles when the user describes the goal in everyday
words and never names the product, the technology or the jargon used in the entry, and when several entries do
almost the same thing.

Your task: for each entry listed under TARGET IDS, write an addition that will be appended to that entry's
description. The original name and description stay; your text only adds to them.

The addition should:
1. Say in plain words what kind of product or service this is, and what it is commonly known as.
2. Name the everyday goals a person would need it for, phrased the way a non-expert would say them, with varied
   verbs and nouns and common non-technical synonyms of the key concepts.
3. Say what sets this entry apart from similar entries in the catalog (data source, region, file format, platform,
   free or paid, read-only or editing), so that close tools are easier to tell apart.

Rules:
- Rely only on the entry's own text and widely known facts about the named product or service. Do not invent
  features the entry does not support.
- Do not name other catalog entries.
- 40 to 70 words per entry, English, no marketing language, no lists or line breaks inside the text.
- The full catalog is given below for context only; write additions only for the TARGET IDS.

Output format: JSON Lines only, one line per target entry in the given order, nothing before or after:
{"id": "<entry id>", "extra": "<addition>"}

Format illustration for a made-up entry (not in the catalog), "ParcelTrack. Track shipments across 1,200 carriers
by tracking number.":
{"id": "parceltrack", "extra": "A package tracking service for online orders and deliveries. Use it to find out where a parcel is, when an order will arrive, whether a delivery is late or stuck, or what happened to something shipped by post or courier. Works from a tracking number and covers many carriers worldwide, rather than a single courier's own tracking page."}
