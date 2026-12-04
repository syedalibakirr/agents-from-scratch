#!/usr/bin/env python3
"""
Build 10: write the public copy of every review.

verdicts.jsonl holds each reviewer's full reply, and those replies describe private code,
so that file stays on my machine. This script writes verdicts_public.csv: one row per
call, with the run, the truth, the batch, the model, which ask, the verdict and the
token counts. No reply text.

A cut-off reply is asked again, so some (run, batch, model, ask) have two rows.
The column "counted" says which one the results use (a readable reply wins).

Run it from the build folder:
    python build-10/make_public_verdicts10.py
"""
import csv, json, os
from reviewer_parse import parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CASES = os.path.join(ROOT, "_private", "build10-cases", "cases.jsonl")

key   = {json.loads(l)["run_id"]: json.loads(l) for l in open(os.path.join(HERE, "answer_key.jsonl")) if l.strip()}
cases = {json.loads(l)["run_id"]: json.loads(l) for l in open(CASES) if l.strip()}

rows, best = [], {}
for i, line in enumerate(open(os.path.join(HERE, "verdicts.jsonl"))):
    if not line.strip():
        continue
    r = json.loads(line)
    verdict = parse(r.get("raw_reply", ""))[0]
    k = (r["run_id"], r["batch"], r["model"], r["repeat"])
    rows.append((k, verdict, r))
    if k not in best or rows[best[k]][1] == "unreadable":
        best[k] = len(rows) - 1

out = os.path.join(HERE, "verdicts_public.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["run_id", "build", "condition", "truth", "test_result", "batch", "model", "ask",
                "verdict", "counted", "first_reviewer_verdict", "tokens_in", "tokens_out"])
    for i, (k, verdict, r) in enumerate(rows):
        rid = r["run_id"]
        w.writerow([rid, cases[rid]["build"], cases[rid]["condition"], key[rid]["truth"], key[rid]["test_result"],
                    r["batch"], r["model"], r["repeat"], verdict, "yes" if best[k] == i else "no",
                    r.get("first_verdict", ""), r.get("tokens_in", 0), r.get("tokens_out", 0)])
print(f"wrote {len(rows)} rows to build-10/verdicts_public.csv ({sum(1 for k in best)} counted)")
