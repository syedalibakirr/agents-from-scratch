"""
Build 9: write the public copy of the reviews.

verdicts.jsonl holds every reviewer's full reply. Those replies describe private code,
so that file stays out of the repo. This script writes verdicts_public.csv: one row per
review with the truth and the verdict, and none of the reply text.

Run it from the build folder:
    python3 build-09/make_public_verdicts.py
"""
import csv, json, os
from reviewer_parse import parse          # the same reader reviewer.py and score.py use

HERE  = os.path.dirname(os.path.abspath(__file__))
ROOT  = os.path.dirname(HERE)
CASES = os.path.join(ROOT, "_private", "build9-cases", "cases.jsonl")   # private; only build and condition are read

key = {}
for line in open(os.path.join(HERE, "answer_key.jsonl")):
    if line.strip():
        row = json.loads(line)
        key[row.get("run_id")] = row.get("label")

group = {}                                 # run_id -> (build, condition); no code is copied
if os.path.exists(CASES):
    for line in open(CASES):
        if line.strip():
            c = json.loads(line)
            group[c.get("run_id")] = (c.get("build") or "", c.get("condition") or "")

# One verdict per (try, view, model, ask), chosen the same way score.py chooses:
# a reply that was cut off and asked again appears twice, and the readable one wins.
best = {}
for line in open(os.path.join(HERE, "verdicts.jsonl")):
    if not line.strip():
        continue
    r = json.loads(line)
    raw = r.get("raw_reply")
    verdict = parse(raw)[0] if raw is not None else (r.get("verdict") or "unreadable")
    k = (r.get("run_id"), r.get("view"), r.get("model") or "", r.get("repeat"))
    if verdict != "unreadable" or k not in best:
        best[k] = (verdict, r.get("tokens_in") or 0, r.get("tokens_out") or 0)

out = os.path.join(HERE, "verdicts_public.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["run_id", "build", "condition", "truth", "view", "model", "ask", "verdict", "tokens_in", "tokens_out"])
    for (run_id, view, model, rep), (verdict, tin, tout) in sorted(best.items(), key=lambda x: (x[0][2], x[0][1], x[0][0], x[0][3])):
        b, cond = group.get(run_id, ("", ""))
        w.writerow([run_id, b, cond, key.get(run_id, ""), view, model, rep, verdict, tin, tout])

print("wrote", len(best), "reviews to build-09/verdicts_public.csv (no reply text)")
