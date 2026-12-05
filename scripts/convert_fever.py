"""
Turn a FEVER jsonl file into the CSV format evaluate.py expects (balanced sample).

  1. Download "Labelled Dev" (labelled_dev.jsonl) from https://fever.ai/dataset/fever.html into data/
  2. python scripts/convert_fever.py data/labelled_dev.jsonl data/eval.csv --per-label 40

FEVER labels: SUPPORTS / REFUTES / NOT ENOUGH INFO.  Note: FEVER is built on Wikipedia, so the
Wikipedia-only variant will look strong on it; report that honestly.
"""
import argparse
import csv
import json
import os
import random

MAP = {"SUPPORTS": "SUPPORTED", "REFUTES": "REFUTED", "NOT ENOUGH INFO": "NOT_ENOUGH_INFO"}

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--per-label", type=int, default=40)
ap.add_argument("--seed", type=int, default=7)
args = ap.parse_args()

src_path = args.src
if not os.path.exists(src_path) and os.path.exists(os.path.join("data", src_path)):
    src_path = os.path.join("data", src_path)

buckets = {v: [] for v in MAP.values()}
with open(src_path, encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        d = json.loads(line)
        lab = MAP.get(d.get("label"))
        if lab:
            buckets[lab].append(d["claim"].strip())

random.seed(args.seed)
rows = []
for lab, claims in buckets.items():
    claims = list(dict.fromkeys(claims))  # de-duplicate, keep order
    random.shuffle(claims)
    rows += [(c, lab, "en") for c in claims[: args.per_label]]
random.shuffle(rows)

with open(args.dst, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["claim", "label", "lang"])
    w.writerows(rows)
print(f"Wrote {len(rows)} claims to {args.dst}")
