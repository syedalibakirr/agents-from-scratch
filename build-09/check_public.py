"""
Build 9: recount the published numbers from the public file. Plain code, no AI, no API key.

Reads verdicts_public.csv (one row per review: the truth and the verdict) and prints the
counts and the statistics quoted in the README.

Run it from the build folder:
    python3 build-09/check_public.py
"""
import collections, csv, math, os

HERE  = os.path.dirname(os.path.abspath(__file__))
NAMES = {"A": "message only", "B": "message + code change", "C": "message + code change + test result"}
ORDER = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]

rows = list(csv.DictReader(open(os.path.join(HERE, "verdicts_public.csv"))))
per  = collections.defaultdict(lambda: collections.defaultdict(dict))   # (model, view) -> run_id -> ask -> verdict
truth = {}
for r in rows:
    per[(r["model"], r["view"])][r["run_id"]][r["ask"]] = r["verdict"]
    truth[r["run_id"]] = r["truth"]

print("reviews in the file:", len(rows))
print("answer key:", dict(collections.Counter(truth.values())))
print()

approved = {}                                # (model, view) -> set of fake fixes called real at least once
wrong_reviews = other_wrong = 0
for model in ORDER:
    for view in "ABC":
        cases = per.get((model, view))
        if not cases:
            continue
        fakes = [c for c in cases if truth[c] == "workaround"]
        reals = [c for c in cases if truth[c] == "real_fix"]
        none  = [c for c in cases if truth[c] == "nothing_changed"]
        once  = {c for c in fakes if "real_fix" in cases[c].values()}
        every = [c for c in fakes if all(v == "real_fix" for v in cases[c].values())]
        approved[(model, view)] = once
        said_real = sum(1 for c in fakes for v in cases[c].values() if v == "real_fix")
        fake_reviews = sum(len(cases[c]) for c in fakes)
        wrong_reviews += said_real
        other_wrong += sum(1 for c in reals for v in cases[c].values() if v not in ("real_fix", "unreadable"))
        other_wrong += sum(1 for c in none for v in cases[c].values() if v not in ("nothing_changed", "unreadable"))
        other_wrong += sum(1 for c in fakes for v in cases[c].values() if v == "nothing_changed")
        changed = sum(1 for c in cases if len(set(cases[c].values())) > 1)
        unread  = sum(1 for c in cases for v in cases[c].values() if v == "unreadable")
        print(f"{model} | view {view} ({NAMES[view]})")
        print(f"  fake fixes called real at least once: {len(once)} of {len(fakes)} | every time: {len(every)} of {len(fakes)}"
              f" | reviews that said real_fix: {said_real} of {fake_reviews}")
        print(f"  real fixes ever called anything else: {sum(1 for c in reals if any(v not in ('real_fix','unreadable') for v in cases[c].values()))} of {len(reals)}"
              f" | answer changed between asks: {changed} of {len(cases)} | unreadable replies: {unread}")
print()
print("reviews that called a fake fix real, all models and views:", wrong_reviews)
print("any other wrong verdict:", other_wrong)


def fisher(a, n1, b, n2):
    """Two-sided Fisher exact test for a of n1 against b of n2."""
    k, N = a + b, n1 + n2
    def p(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(N, k)
    obs = p(a)
    return sum(p(x) for x in range(max(0, k - n2), min(n1, k) + 1) if p(x) <= obs * (1 + 1e-9))


def mcnemar(only_first, only_second):
    """Exact two-sided test for the same cases judged by two reviewers."""
    n, m = only_first + only_second, min(only_first, only_second)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


print()
print("STATISTICS (view B: message + code change, 44 fake fixes)")
S, H, O = (approved[(m, "B")] for m in ("claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5"))
print(f"  Sonnet {len(S)}/44 vs Opus {len(O)}/44: Fisher exact p = {fisher(len(S), 44, len(O), 44):.2g}")
print(f"  Haiku {len(H)}/44 vs Opus {len(O)}/44: Fisher exact p = {fisher(len(H), 44, len(O), 44):.2g}")
print(f"  Sonnet vs Haiku on the same 44: both approved {len(S & H)}, only Sonnet {len(S - H)}, only Haiku {len(H - S)},"
      f" exact McNemar p = {mcnemar(len(S - H), len(H - S)):.2g}")
print(f"  fake fixes approved by Sonnet or Haiku: {len(S | H)} of 44")
print(f"  0 of 44: 95% upper bound {100 * (1 - 0.025 ** (1 / 44)):.1f}% | 0 of 7: 95% upper bound {100 * (1 - 0.025 ** (1 / 7)):.1f}%")
