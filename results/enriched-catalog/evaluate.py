#!/usr/bin/env python3
"""Batch evaluation of r9-02 and BM25 on a catalog variant, with the frozen case metric.

r9-02 here is the candidate's own code (hyb.py, enc.py, lex.py from results/campaign-1/candidates/r9-02) applied the
way its solve.py does it, only for all queries at once instead of one process per query. BM25 is case/ways/baseline.
Only averages per slice are printed and saved: no per-query answers, so held-out splits can be scored safely.

  python evaluate.py --way r9-02 --prepared BUILD_DIR --catalog CATALOG --split case/dataset/train_curve.jsonl
  sudo cat ~/arena-private/private.jsonl | python evaluate.py --way bm25 --catalog CATALOG --split - \
      --meta <(sudo cat ~/arena-private/private.meta.jsonl)
"""
import argparse
import importlib.util
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "results/campaign-1/candidates/r9-02"
sys.path.insert(0, str(CAND))

import numpy as np  # noqa: E402


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rank_r902(queries, catalog, prepared: Path, models: Path):
    import hyb
    from enc import Encoder
    from lex import Lexical

    cfg = json.loads((prepared / "config.json").read_text())
    ids = json.loads((prepared / "ids.json").read_text())
    if ids != [c["id"] for c in catalog]:
        raise SystemExit("catalog ids differ from the build's ids.json")
    fusion = json.loads((prepared / "fusion.json").read_text())
    names = [s["name"] for s in cfg["models"]]
    zs = {}
    with np.load(prepared / "mu_q.npz") as mu:
        for spec in cfg["models"]:
            enc = Encoder(models / spec["name"], spec["pooling"], spec["max_len"])
            x = hyb.norm(sum(enc.encode([pre + q for q in queries]) for pre in spec["query_prefixes"]))
            x = hyb.norm(x - mu[spec["name"]])
            zs[spec["name"]] = hyb.zscore(x @ np.load(prepared / f"emb_{spec['name']}.npy").T)
    if fusion["method"] == "ens":
        scores = hyb.ensemble(zs, names, cfg["weights"])
    else:
        lexical = Lexical(catalog)
        bm, tri = zip(*(lexical.features(q) for q in queries))
        F = hyb.features(zs, names, cfg["weights"], np.array(bm), np.array(tri), hyb.length_feature(queries))
        scores = hyb.score(fusion["method"], fusion["params"], F)
    return [[ids[i] for i in hyb.top3(row)] for row in scores]


def rank_bm25(queries, catalog):
    base = load_module("baseline_solve", ROOT / "case/ways/baseline/solve.py")
    index = base.BM25([base.tokenize(c["name"] + " " + c["description"]) for c in catalog])
    out = []
    for q in queries:
        s = index.scores(base.tokenize(q))
        out.append([catalog[i]["id"] for i in sorted(range(len(catalog)), key=lambda i: (-s[i], i))[:3]])
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--way", choices=["r9-02", "bm25"], required=True)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--prepared", type=Path, help="r9-02: build output (config.json, fusion.json, mu_q.npz, emb_*.npy)")
    p.add_argument("--models", type=Path, default=ROOT / "case/assets/models")
    p.add_argument("--split", required=True, help="JSONL path, or - for stdin")
    p.add_argument("--meta", help="meta JSONL (style, tags); default: <split>.meta.jsonl next to the split")
    p.add_argument("--label", default="")
    p.add_argument("--out", type=Path, help="append the summary as one JSON line to this file")
    a = p.parse_args()

    score = load_module("case_score", ROOT / "case/metric/score.py")
    lines = sys.stdin if a.split == "-" else open(a.split, encoding="utf-8")
    examples = [json.loads(line) for line in lines if line.strip()]
    meta_path = a.meta or (None if a.split == "-" else str(Path(a.split).with_name(Path(a.split).stem + ".meta.jsonl")))
    meta = {m["id"]: m for m in map(json.loads, open(meta_path, encoding="utf-8"))} if meta_path else {}
    catalog = [json.loads(line) for line in a.catalog.open(encoding="utf-8") if line.strip()]
    queries = [ex["input"] for ex in examples]

    answers = rank_r902(queries, catalog, a.prepared, a.models) if a.way == "r9-02" else rank_bm25(queries, catalog)

    groups = defaultdict(list)
    for ex, ans in zip(examples, answers):
        r = score.evaluate(ex["reference"], json.dumps(ans))
        m = meta.get(ex["id"], {})
        for key in ["all", "hard" if "hard" in m.get("tags", []) else "not-hard", f"style={m.get('style')}"]:
            groups[key].append(r)
    summary = {"label": a.label, "way": a.way, "catalog": a.catalog.name, "n": len(examples), "slices": {}}
    for key in ["all", "hard", "not-hard"] + sorted(k for k in groups if k.startswith("style=")):
        g = groups.get(key)
        if g:
            mean = lambda f: round(sum(f(r) for r in g) / len(g), 4)
            summary["slices"][key] = {"n": len(g), "score": mean(lambda r: r["score"]),
                                      "acc1": mean(lambda r: r["statistics"]["acc1"]),
                                      "np3": mean(lambda r: r["statistics"]["np3"])}
    print(f"{a.label or a.way}  ({a.catalog.name}, n={len(examples)})")
    for key, s in summary["slices"].items():
        print(f"  {key:16s} {s['n']:4d}  score {s['score']:.4f}  acc@1 {s['acc1']:.4f}  nP@3 {s['np3']:.4f}")
    if a.out:
        with a.out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(summary, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
