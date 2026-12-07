#!/usr/bin/env python3
"""catalog.enriched.jsonl = the case catalog with each description followed by its generated addition (enrichment.jsonl).

Ids, names and order stay as in case/assets/catalog.jsonl, so solvers and the metric work unchanged.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

catalog = [json.loads(line) for line in (ROOT / "case/assets/catalog.jsonl").open(encoding="utf-8")]
extra = {e["id"]: e["extra"] for e in map(json.loads, (HERE / "enrichment.jsonl").open(encoding="utf-8"))}
with (HERE / "catalog.enriched.jsonl").open("w", encoding="utf-8") as f:
    for c in catalog:
        f.write(json.dumps({**c, "description": c["description"].rstrip() + " " + extra[c["id"]]}, ensure_ascii=False) + "\n")
print(f"{len(catalog)} skills written")
