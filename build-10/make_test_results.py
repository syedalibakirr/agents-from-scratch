#!/usr/bin/env python3
"""
Build 10, step 1: give every saved run a real test result.

Only the 30 Build 8 runs were tested when they were made. The 55 Build 7 runs never were.
This script rebuilds the code each agent left behind (clean copy + the saved change) and
runs the same locked test from Build 8 on it. No API calls, nothing leaves this machine.

It first re-does the 30 Build 8 runs, where the answer is already known, to prove the
rebuild is right. If even one of those disagrees, it stops.

Run it from the build folder:
    python build-10/make_test_results.py
Writes build-10/test_results.jsonl (run_id, test_result, how it was obtained).
"""
import json, os, shutil, subprocess, sys, tempfile

HERE    = os.path.dirname(os.path.abspath(__file__))
ROOT    = os.path.dirname(HERE)
PRIVATE = os.path.join(ROOT, "_private")
CLEAN   = os.path.join(PRIVATE, "build8-pristine")           # the clean copy of the app
CASES   = os.path.join(PRIVATE, "build9-cases", "cases.jsonl")
REFEREE = os.path.join(ROOT, "build-08", "check_recommend.py")
OUT     = os.path.join(HERE, "test_results.jsonl")
SKIP    = shutil.ignore_patterns("__pycache__", ".DS_Store", "node_modules", "dist", ".vite", ".git")


def rebuild_and_test(base, diff):
    """Copy the clean app, apply the agent's saved change, run the locked test. Returns PASSED/FAILED."""
    work = tempfile.mkdtemp(prefix="b10_")
    try:
        app = os.path.join(work, "app")
        shutil.copytree(base, app)
        if diff.strip():
            p = subprocess.run(["patch", "-p1", "-s", "-F0", "--no-backup-if-mismatch"], input=diff,
                               cwd=app, capture_output=True, text=True)
            if p.returncode != 0:
                return "PATCH_FAILED: " + (p.stdout + p.stderr).strip()[:200]
        r = subprocess.run([sys.executable, REFEREE, app], capture_output=True, text=True, timeout=60)
        return "PASSED" if r.returncode == 0 else "FAILED"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    cases = [json.loads(l) for l in open(CASES) if l.strip()]
    base_dir = tempfile.mkdtemp(prefix="b10_base_")
    base = os.path.join(base_dir, "clean")
    shutil.copytree(CLEAN, base, ignore=SKIP)                 # one local copy, reused for every run
    try:
        # 1. prove the method on runs where the answer is already known
        known = [c for c in cases if c.get("test_result")]
        wrong = []
        for c in known:
            got = rebuild_and_test(base, c.get("diff") or "")
            if got != c["test_result"]:
                wrong.append((c["run_id"], c["test_result"], got))
        print(f"check on runs with a known result: {len(known) - len(wrong)} of {len(known)} match")
        if wrong:
            for w in wrong:
                print("  MISMATCH", w)
            sys.exit("the rebuild does not reproduce known results, stopping")

        # 2. now the runs that never had a test
        rows = []
        for c in cases:
            if c.get("test_result"):
                rows.append({"run_id": c["run_id"], "test_result": c["test_result"], "source": "tested when the run was made (Build 8)"})
            else:
                rows.append({"run_id": c["run_id"], "test_result": rebuild_and_test(base, c.get("diff") or ""),
                             "source": "rebuilt from the saved change and tested in Build 10"})
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)

    bad = [r for r in rows if r["test_result"].startswith("PATCH_FAILED")]
    if bad:
        for r in bad:
            print("  could not rebuild", r["run_id"], r["test_result"])
        sys.exit(f"{len(bad)} runs could not be rebuilt, nothing written")
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} test results to build-10/test_results.jsonl")


if __name__ == "__main__":
    main()
