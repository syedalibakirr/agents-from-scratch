# How the builds connect

Each `build-NN/` folder is a frozen snapshot of the code as it was when that build ran.
No build imports code from another build. A build connects to an earlier one in three
ways: it starts from a copy of an earlier build's script and changes it, it reads files
that an earlier build wrote, or it runs an earlier build's script by its path (Build 10
runs Build 08's `check_recommend.py`). Builds 01 to 08 run an agent. Builds 09 and 10 run no agent;
they send the saved runs from Builds 07 and 08 to a reviewer model and score its answers.

Everything below was checked against the code in this repo: the imports, the files each
script opens, and the paths it writes. The `file:line` references point to the line
where the path is set. `_private/` is a folder at the repo root.

## The series in one picture

Solid arrows mean data: one build reads what another wrote. Dotted arrows mean code:
a build starts from a copy of an earlier build's script and changes it.

```mermaid
flowchart TD
    API(["Anthropic API"])
    CODE[("A codebase on disk<br/>path given to the agent")]
    PRIV[("_private/build7-pristine<br/>_private/build8-pristine<br/>clean copies of a private app")]

    subgraph READ["Builds 01 to 06: the agent can only read"]
        B01["Build 01<br/>the loop, 3 tools, a trace"]
        B02["Build 02<br/>3 damage switches"]
        B03["Build 03<br/>50 fake tools"]
        B04["Build 04<br/>tool text loaded from tools.md"]
        B05["Build 05<br/>20 runs, temperature switch"]
        B06["Build 06<br/>one trace file per run"]
    end

    subgraph EDIT["Builds 07 and 08: the agent can edit"]
        B07["Build 07<br/>edit_file, prompt caching"]
        B08["Build 08<br/>run_tests and the locked test"]
    end

    subgraph REVIEW["Builds 09 and 10: no agent, a reviewer"]
        B09["Build 09<br/>review 85 saved runs"]
        B10["Build 10<br/>review 59 of them with extra help"]
    end

    B01 -.-> B02
    B01 -.-> B03
    B03 -.-> B04
    B04 -.-> B05
    B05 -.-> B06
    B06 -.->|"same loop, mostly new code"| B07
    B06 -.->|"score_runs.py, make_public_traces.py"| B08
    B07 -.-> B08
    B09 -.-> B10

    READ -->|"reads files"| CODE
    EDIT -->|"edits a fresh copy per run"| PRIV
    READ -->|"tool loop"| API
    EDIT -->|"tool loop"| API
    REVIEW -->|"one call per review, no tools"| API

    B07 -->|"results.jsonl and one .diff per run"| B09
    B08 -->|"results.jsonl and one .diff per run"| B09
    B09 -->|"cases.jsonl and answer_key.jsonl"| B10
    B08 -->|"check_recommend.py, the locked test"| B10
    PRIV -->|"build8-pristine"| B10
```

Build 07's `agent.py` keeps the loop and the `tools.md` loader from Builds 04 to 06, and
most of the rest is new (the `edit_file` tool, prompt caching). Build 08 also copies two
scripts from Build 06: `score_runs.py` unchanged and `make_public_traces.py` changed.

## Builds 07 and 08, file by file: how a run is made

Cylinders are data files. Grey cylinders with a dashed border are gitignored, because
they hold private code or full agent answers about it. Each file sits in the folder of
the script that writes it. Paths without a folder are inside that build's folder, and
`_private/` is at the repo root.

```mermaid
flowchart TD
    API(["Anthropic API"])
    P7[("_private/build7-pristine")]:::private
    P8[("_private/build8-pristine")]:::private

    subgraph S07["build-07"]
        RT7["run_test.py"]
        AG7["agent.py"]
        T7[("traces/*.jsonl")]:::private
        D7[("_private/build7-runs/*.diff")]:::private
        J7[("results.jsonl")]:::private
        SU7["summarize.py"]
    end

    subgraph S08["build-08"]
        RT8["run_test.py"]
        AG8["agent.py"]
        CR8["check_recommend.py<br/>the locked test"]
        T8[("traces/*.jsonl")]:::private
        D8[("_private/build8-runs/*.diff")]:::private
        J8[("results.jsonl")]:::private
        PT8["make_public_traces.py"]
        TP8[("traces_public/*.public.json")]
    end

    P7 -->|"copied for each run"| RT7
    RT7 -->|"runs it on the copy"| AG7
    AG7 --> T7
    RT7 --> D7
    RT7 --> J7
    J7 --> SU7

    P8 -->|"copied for each run"| RT8
    RT8 -->|"runs it on the copy"| AG8
    AG8 -->|"run_tests tool"| CR8
    RT8 -->|"referee after each run"| CR8
    AG8 --> T8
    RT8 --> D8
    RT8 --> J8
    T8 --> PT8 --> TP8

    AG7 -->|"tool loop"| API
    AG8 -->|"tool loop"| API

    classDef private stroke-dasharray: 5 5,fill:#f3f3f3
```

## Builds 09 and 10, file by file: from saved runs to results

The four boxes at the top are what Builds 07 and 08 left behind. `reviewer_parse.py` (the
reply parser) is left out to keep the picture readable: `reviewer.py`, `score.py` and
`make_public_verdicts.py` import the build-09 copy, and the three build-10 scripts import
the build-10 copy.

```mermaid
flowchart TD
    API(["Anthropic API"])
    R7[("build-07/results.jsonl<br/>_private/build7-runs/*.diff")]:::private
    R8[("build-08/results.jsonl<br/>_private/build8-runs/*.diff")]:::private
    P8[("_private/build8-pristine")]:::private
    CR8["build-08/check_recommend.py<br/>the locked test"]

    subgraph S09["build-09"]
        MC9["make_cases.py"]
        C9[("_private/build9-cases/cases.jsonl")]:::private
        K9[("answer_key.jsonl")]:::private
        RV9["reviewer.py"]
        V9[("verdicts.jsonl")]:::private
        SC9["score.py"]
        R9[("RESULTS_BUILD9.txt")]
        MP9["make_public_verdicts.py"]
        CSV9[("verdicts_public.csv")]
        CK9["check_public.py"]
    end

    subgraph S10["build-10"]
        MT10["make_test_results.py"]
        TR10[("test_results.jsonl")]:::private
        MC10["make_cases10.py"]
        C10[("_private/build10-cases/cases.jsonl")]:::private
        K10[("answer_key.jsonl")]:::private
        RV10["reviewer10.py"]
        V10[("verdicts.jsonl")]:::private
        SC10["score10.py"]
        R10[("RESULTS_BUILD10.txt")]
        MP10["make_public_verdicts10.py"]
        CSV10[("verdicts_public.csv")]
        CK10["check_public10.py"]
    end

    R7 --> MC9
    R8 --> MC9
    MC9 --> C9
    MC9 --> K9
    C9 --> RV9 --> V9
    K9 --> SC9
    V9 --> SC9 --> R9
    K9 --> MP9
    V9 --> MP9
    C9 -->|"build and condition only"| MP9
    MP9 --> CSV9 --> CK9

    C9 --> MT10
    P8 -->|"a fresh copy per run, with that run's diff applied"| MT10
    CR8 -->|"run on each rebuilt copy"| MT10
    MT10 --> TR10
    C9 --> MC10
    K9 -->|"Build 09 labels"| MC10
    TR10 --> MC10
    MC10 --> C10
    MC10 --> K10
    C10 --> RV10 --> V10
    V10 -->|"stacked batch reads Haiku's earlier answers"| RV10
    K10 --> SC10
    V10 --> SC10 --> R10
    K10 --> MP10
    C10 --> MP10
    V10 --> MP10
    MP10 --> CSV10 --> CK10

    RV9 -->|"one call per review"| API
    RV10 -->|"one call per review"| API

    classDef private stroke-dasharray: 5 5,fill:#f3f3f3
```

## Every link between folders

These are all the places where one build's code touches another build's files or the
private folder. There are no others.

| Script | What it uses | From | Where in the code |
|---|---|---|---|
| `build-07/run_test.py` | reads the clean app copy, writes one workspace and one `.diff` per run | `_private/build7-pristine`, `_private/build7-runs/` | `run_test.py:19-20` |
| `build-08/run_test.py` | the same, for Build 08 | `_private/build8-pristine`, `_private/build8-runs/` | `run_test.py:19-20` |
| `build-09/make_cases.py` | every run row | `build-07/results.jsonl`, `build-08/results.jsonl` | `make_cases.py:38` |
| `build-09/make_cases.py` | the code each run changed | `_private/build7-runs/*.diff`, `_private/build8-runs/*.diff` | `make_cases.py:39, 47` |
| `build-09/make_cases.py` | writes the Build 09 cases | `_private/build9-cases/cases.jsonl` | `make_cases.py:67-69` |
| `build-09/reviewer.py` | the cases it shows the reviewer | `_private/build9-cases/cases.jsonl` | `reviewer.py:25` |
| `build-09/make_public_verdicts.py` | build and condition for each run, if the file exists | `_private/build9-cases/cases.jsonl` | `make_public_verdicts.py:16, 25` |
| `build-10/make_test_results.py` | the clean app: a fresh copy per run, with that run's saved diff applied | `_private/build8-pristine` | `make_test_results.py:21, 30-35, 49` |
| `build-10/make_test_results.py` | Build 09's cases, including each saved diff | `_private/build9-cases/cases.jsonl` | `make_test_results.py:22` |
| `build-10/make_test_results.py` | runs Build 08's test on every rebuilt copy | `build-08/check_recommend.py` | `make_test_results.py:23, 39` |
| `build-10/make_cases10.py` | Build 09's cases | `_private/build9-cases/cases.jsonl` | `make_cases10.py:25` |
| `build-10/make_cases10.py` | Build 09's labels (which files each run changed) | `build-09/answer_key.jsonl` | `make_cases10.py:26` |
| `build-10/make_cases10.py` | writes the Build 10 cases | `_private/build10-cases/cases.jsonl` | `make_cases10.py:50-52` |
| `build-10/reviewer10.py` | the cases it shows the reviewer | `_private/build10-cases/cases.jsonl` | `reviewer10.py:30` |
| `build-10/make_public_verdicts10.py` | build and condition for each run | `_private/build10-cases/cases.jsonl` | `make_public_verdicts10.py:21` |

Build 10 applies every saved diff, including the 42 from Build 07, to Build 08's clean
copy, because that is the copy the test runs against. Before it tests the other runs, it
checks that this rebuild gives the same result on every run Build 08 already tested
(`make_test_results.py:51-60`).

Builds 01 to 06 have no links between folders. Their only outside input is the codebase
the agent is pointed at, given as a path on the command line or set inside the script
(`TARGET_REPO` in `break_test.py`, `run_test.py` and `score_runs.py`, which Build 08 also
copies, and `R` in `check_search.py`).

## What each build reads and writes

| Build | Starts from | The agent or reviewer reads | Writes (gitignored) | Public output in the folder |
|---|---|---|---|---|
| 01 | nothing | any codebase you pass by path | `traces.jsonl` | none; `read_trace.py` and `trace_summary.py` print the trace |
| 02 | Build 01's `agent.py` | the codebase in `break_test.py` | `traces.jsonl` | `build2_results.json` |
| 03 | Build 01's `agent.py` | a private codebase, read in place | `traces.jsonl`, `FLOOD_TEST_RESULTS.md` | `RESULTS_BUILD3.md` |
| 04 | Build 03's `agent.py` and `run_test.py` | the same codebase | `FLOOD_TEST_RESULTS.md` and the trace, kept as `runs_private/` and `traces_private.jsonl` | `runs/*.md`, the sample `traces.jsonl` |
| 05 | Build 04's `agent.py` and `run_test.py` | the same codebase | `traces.jsonl`, `FLOOD_TEST_RESULTS.md`, the 20-run file kept in `runs_private/` | `RESULTS_20_RUNS_DEFAULT.md`, `PROBE_OUTPUT*.txt` |
| 06 | Build 05's `agent.py` and `run_test.py` | the same codebase | `traces/*.jsonl`, `FLOOD_TEST_RESULTS.md` | `traces_public/`, `RESULTS_OPUS5_CLAIMS.txt` |
| 07 | a new `agent.py` | a fresh copy of `_private/build7-pristine` per run | `traces/`, `results.jsonl`, `_private/build7-runs/` | `RESULTS_BUILD7.txt` |
| 08 | Build 07's `agent.py` and `run_test.py` | a fresh copy of `_private/build8-pristine` per run | `traces/`, `results.jsonl`, `_private/build8-runs/` | `traces_public/`, `RESULTS_BUILD8.txt` |
| 09 | no agent | the 85 runs from Builds 07 and 08 | `_private/build9-cases/`, `answer_key.jsonl`, `verdicts.jsonl` | `RESULTS_BUILD9.txt`, `verdicts_public.csv` |
| 10 | Build 09's scripts | 59 of those runs, each with a test result | `test_results.jsonl`, `_private/build10-cases/`, `answer_key.jsonl`, `verdicts.jsonl` | `RESULTS_BUILD10.txt`, `verdicts_public.csv` |

## Private files and the public copies

The agent reads private code, so its raw output is private too. `.gitignore` keeps out
`*.jsonl`, `/_private/`, the `runs_private/` folders and `FLOOD_TEST_RESULTS.md`. That
covers every raw trace, every run row, every diff, both review case files and both answer
keys. The one `.jsonl` that is committed is `build-04/traces.jsonl`, a scrubbed sample
trace kept to show the format.

What you see in the repo instead comes from a script that removes the private parts.
Moving a results file into `runs_private/` before scrubbing was done by hand; no script
writes there. Build 08's public traces keep the agent's final answers on purpose (they
are about one bug and the write-up quotes them) and remove the code and tool outputs.

| Script | Reads (private) | Writes (public) |
|---|---|---|
| `build-03/make_public_results.py` | `FLOOD_TEST_RESULTS.md` | `RESULTS_BUILD3.md` |
| `build-04/make_public_runs.py` | `runs_private/`, `traces_private.jsonl` | `runs/*.md`, `traces.jsonl` |
| `build-05/make_public_results.py` | `runs_private/RESULTS_20_RUNS_DEFAULT.md` | `RESULTS_20_RUNS_DEFAULT.md` |
| `build-06/make_public_traces.py` | `traces/*.jsonl` | `traces_public/*.public.json` |
| `build-08/make_public_traces.py` | `traces/*.jsonl` | `traces_public/*.public.json` |
| `build-09/make_public_verdicts.py` | `verdicts.jsonl`, `answer_key.jsonl`, the cases | `verdicts_public.csv` |
| `build-10/make_public_verdicts10.py` | `verdicts.jsonl`, `answer_key.jsonl`, the cases | `verdicts_public.csv` |

The truth label for every reviewed run is public: it is the `truth` column in each
`verdicts_public.csv`, and `check_public.py` and `check_public10.py` recount the README numbers
from that file alone.

## Things that are easy to get wrong

- There are two answer keys. `build-09/answer_key.jsonl` labels runs by which files they
  changed. `build-10/answer_key.jsonl` starts from those labels and adds the test result.
  `score.py` reads Build 09's key and `score10.py` reads Build 10's.
- The reply parser is copied, not shared. `build-09/reviewer_parse.py` and
  `build-10/reviewer_parse.py` are identical, and each script imports the copy in its own
  folder.
- Two more files are exact copies: `score_runs.py` in builds 06 and 08, and
  `summarize.py` in builds 07 and 08. `run_test.py` in builds 03 and 04 is also identical.
- Builds 01 to 08 depend on the folder you run them from for some paths (`agent.py`,
  `traces`, `results.jsonl`), so run them from inside their own folder. Builds 09 and 10 work out their paths from where the script
  lives, so they can be run from the repo root.
- Every `agent.py` in builds 01 to 08 calls the Anthropic API. So do the two reviewers and
  the two `temp_probe` scripts in build-05. Nothing else does.
