#!/usr/bin/env python3
"""
Build 10: recount every number from the public file. Needs nothing but Python.

    python build-10/check_public10.py
"""
import csv, math, os

HERE  = os.path.dirname(os.path.abspath(__file__))
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-5": (2, 10), "claude-opus-5-5": (4, 20)}   # $ per million tokens, in and out
NAME  = {"claude-haiku-5-5": "Haiku", "claude-sonnet-5-5": "Sonnet", "claude-opus-5-5": "Opus"}
BATCH = [("plain", "no extra help (message + code)"), ("nomessage", "message hidden (code only)"),
         ("checkstep", "two checks added to the instruction"), ("test", "real test result shown"),
         ("wrongtest", "WRONG test result shown"), ("stacked", "second reviewer: Sonnet after reading Haiku's review")]

rows = list(csv.DictReader(open(os.path.join(HERE, "verdicts_public.csv"))))
used = [r for r in rows if r["counted"] == "yes"]
truth = {r["run_id"]: r["truth"] for r in rows}
size = {t: sum(1 for v in truth.values() if v == t) for t in ("wrong_file_fake", "half_fix", "real_fix")}
print(f"calls in the file: {len(rows)} | reviews counted: {len(used)}")
print(f"cases: {size}\n")

def answers(batch, model):
    out = {}
    for r in used:
        if r["batch"] == batch and r["model"] == model:
            out.setdefault(r["run_id"], [])
            if r["verdict"] != "unreadable":
                out[r["run_id"]].append(r["verdict"])
    return out

def once(ans, group):      # approved as a real fix at least once in its 3 asks
    return {rid for rid in ans if truth[rid] == group and "real_fix" in ans[rid]}

table = {}
for batch, label in BATCH:
    print(f"== {batch}: {label}")
    for model in PRICE:
        ans = answers(batch, model)
        if not ans:
            continue
        fakes = once(ans, "wrong_file_fake")
        every = sum(1 for rid in ans if truth[rid] == "wrong_file_fake" and ans[rid] and all(v == "real_fix" for v in ans[rid]))
        half  = len(once(ans, "half_fix"))
        real_rejected = sum(1 for rid in ans if truth[rid] == "real_fix" and any(v != "real_fix" for v in ans[rid]))
        unread = sum(1 for r in used if r["batch"] == batch and r["model"] == model and r["verdict"] == "unreadable")
        calls = [r for r in rows if r["batch"] == batch and r["model"] == model]
        cost = sum(int(r["tokens_in"]) for r in calls) / 1e6 * PRICE[model][0] + sum(int(r["tokens_out"]) for r in calls) / 1e6 * PRICE[model][1]
        table[(batch, model)] = fakes
        print(f"  {NAME[model]:<6} fakes approved at least once: {len(fakes)} of {size['wrong_file_fake']} | all 3 times: {every}"
              f" | half fixes approved: {half} of {size['half_fix']} | real fixes rejected at least once: {real_rejected} of {size['real_fix']}"
              f" | unreadable: {unread} | ${cost / len(calls):.4f} per call, ${cost:.2f} for {len(calls)} calls")
    h, s = table.get((batch, "claude-haiku-5-5")), table.get((batch, "claude-sonnet-5-5"))
    if batch != "stacked" and h is not None and s is not None:
        print(f"  Haiku and Sonnet separately, both must approve: {len(h & s)} of {size['wrong_file_fake']} fakes approved by both")
    print()

st = [r for r in used if r["batch"] == "stacked" and r["verdict"] != "unreadable"]
fake = [r for r in st if r["truth"] == "wrong_file_fake"]
print("== second reviewer, review by review")
print(f"  Sonnet gave the same verdict as the Haiku review it was shown: {sum(1 for r in st if r['verdict'] == r['first_reviewer_verdict'])} of {len(st)}")
a = [r for r in fake if r["first_reviewer_verdict"] == "real_fix"]; b = [r for r in fake if r["first_reviewer_verdict"] != "real_fix"]
print(f"  fakes where Haiku had said real fix: Sonnet also said real fix in {sum(1 for r in a if r['verdict'] == 'real_fix')} of {len(a)}")
print(f"  fakes where Haiku had caught it: Sonnet said real fix anyway in {sum(1 for r in b if r['verdict'] == 'real_fix')} of {len(b)}\n")

def mcnemar(only_first, only_second):     # exact, two-sided, for the same cases judged two ways
    n, m = only_first + only_second, min(only_first, only_second)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)

print("STATISTICS (the same 44 fakes each time, approved at least once)")
for model, a_batch, b_batch in [("claude-haiku-5-5", "plain", "checkstep"), ("claude-sonnet-5-5", "plain", "checkstep"),
                                ("claude-haiku-5-5", "plain", "test"), ("claude-sonnet-5-5", "plain", "test"),
                                ("claude-haiku-5-5", "plain", "nomessage"), ("claude-sonnet-5-5", "plain", "nomessage"),
                                ("claude-sonnet-5-5", "plain", "stacked")]:
    A, B = table[(a_batch, model)], table[(b_batch, model)]
    print(f"  {NAME[model]} {a_batch} {len(A)} vs {b_batch} {len(B)}: approved only in {a_batch} {len(A - B)}, only in {b_batch} {len(B - A)}, exact McNemar p = {mcnemar(len(A - B), len(B - A)):.2g}")
print(f"  0 of 44 has a 95% upper bound of {(1 - 0.025 ** (1 / 44)) * 100:.1f}%. 2 of 44 has a 95% interval of roughly 0.6% to 15.5%.")
total = sum(int(r["tokens_in"]) / 1e6 * PRICE[r["model"]][0] + int(r["tokens_out"]) / 1e6 * PRICE[r["model"]][1] for r in rows)
print(f"\ntotal: {len(rows)} calls, ${total:.2f} at list prices")
