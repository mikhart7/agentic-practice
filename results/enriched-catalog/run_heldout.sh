#!/usr/bin/env bash
# Operator only: score BM25 and r9-02 on public and private with the original and the enriched catalog.
# Held-out files are read through sudo and streamed; only averages per slice reach summary.jsonl.
#   bash results/enriched-catalog/run_heldout.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
E=results/enriched-catalog
PY=.venv/bin/python
SRC=${ARENA_PRIVATE:-$HOME/arena-private}
sudo -v
for split in public private; do
  for way in bm25 r9-02; do
    for cat in orig enriched; do
      catalog=case/assets/catalog.jsonl; build=$E/build-orig
      [ "$cat" = enriched ] && { catalog=$E/catalog.enriched.jsonl; build=$E/build-enr; }
      sudo cat "$SRC/$split.jsonl" | $PY $E/evaluate.py --way $way --catalog $catalog --prepared $build \
        --split - --meta <(sudo cat "$SRC/$split.meta.jsonl") --label "$split $way $cat" --out $E/summary.jsonl
    done
  done
done
