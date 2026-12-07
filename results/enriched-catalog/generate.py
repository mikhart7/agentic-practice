#!/usr/bin/env python3
"""Generate additions to skill descriptions with a fresh Claude Code process (no tools, no project context).

The generator sees only prompt.md and the catalog (id, name, description). It never sees queries of any split.
Catalog order groups close skills together, so contiguous batches keep most neighbours in the same call.

  python results/enriched-catalog/generate.py            # writes enrichment.jsonl next to this file
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL = "claude-sonnet-5-5"
BATCHES = 4


def call(prompt: str, workdir: str) -> str:
    argv = ["claude", "-p", "--model", MODEL, "--tools", "", "--no-session-persistence",
            "--strict-mcp-config", "--output-format", "text"]
    out = subprocess.run(argv, input=prompt, capture_output=True, text=True, cwd=workdir, timeout=1800)
    if out.returncode:
        raise RuntimeError(out.stderr[-2000:])
    return out.stdout


def main() -> None:
    catalog = [json.loads(line) for line in (ROOT / "case/assets/catalog.jsonl").open(encoding="utf-8")]
    head = (HERE / "prompt.md").read_text(encoding="utf-8")
    listing = "\n".join(json.dumps({k: c[k] for k in ("id", "name", "description")}, ensure_ascii=False)
                        for c in catalog)
    size = -(-len(catalog) // BATCHES)
    batches = [catalog[i:i + size] for i in range(0, len(catalog), size)]
    prompt = lambda ids: f"{head}\nCATALOG:\n{listing}\n\nTARGET IDS:\n" + "\n".join(ids)
    raw = HERE / "raw"
    raw.mkdir(exist_ok=True)
    extra = {}

    def collect(ids: list[str], text: str) -> None:
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("{"):
                rec = json.loads(line)
                if rec["id"] in ids:
                    extra[rec["id"]] = rec["extra"].strip()

    with tempfile.TemporaryDirectory() as empty, ThreadPoolExecutor(len(batches)) as pool:
        outputs = list(pool.map(lambda b: call(prompt([c["id"] for c in b]), empty), batches))
        for i, (b, text) in enumerate(zip(batches, outputs)):
            (raw / f"batch-{i}.jsonl").write_text(text, encoding="utf-8")
            collect([c["id"] for c in b], text)
        missing = [c["id"] for c in catalog if c["id"] not in extra]
        if missing:  # one retry for ids the model skipped
            text = call(prompt(missing), empty)
            (raw / "retry.jsonl").write_text(text, encoding="utf-8")
            collect(missing, text)
    missing = [c["id"] for c in catalog if c["id"] not in extra]
    if missing:
        sys.exit(f"missing additions for {len(missing)} ids: {missing[:10]}")
    with (HERE / "enrichment.jsonl").open("w", encoding="utf-8") as f:
        for c in catalog:
            f.write(json.dumps({"id": c["id"], "extra": extra[c["id"]]}, ensure_ascii=False) + "\n")
    words = [len(extra[c["id"]].split()) for c in catalog]
    print(f"{len(extra)} additions, words min {min(words)} mean {sum(words) / len(words):.0f} max {max(words)}")


if __name__ == "__main__":
    main()
