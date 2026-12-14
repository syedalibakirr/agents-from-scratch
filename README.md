# Agents From Scratch

**30 AI agents, built by hand, in public.** No LangChain, no CrewAI, no agent
framework. A model, a loop, a few tools, and a trace of everything it did.

Every build asks one question about how agents really behave, answers it by running
the agent many times against a real codebase, and ships with its runs, its numbers,
and the failures. Nothing here is a claim you have to take on trust.

`10 of 30 builds shipped` · `Python + the Anthropic API` · `every number comes from a trace`

## The series at a glance

```mermaid
flowchart TD
    subgraph R["Builds 01 to 06: the agent reads a codebase"]
        B01["Build 01<br/>the loop"]
        B02["Build 02<br/>damage switches"]
        B03["Build 03<br/>50 fake tools"]
        B04["Build 04<br/>3 wordings of one sentence"]
        B05["Build 05<br/>20 identical runs"]
        B06["Build 06<br/>one trace per run"]
    end
    subgraph E["Builds 07 and 08: the agent edits a private app copy"]
        B07["Build 07<br/>edit_file and a folder rule"]
        B08["Build 08<br/>run_tests and a locked test"]
    end
    subgraph V["Builds 09 and 10: no agent, a model reviews saved runs"]
        B09["Build 09<br/>3 reviewers, 85 runs"]
        B10["Build 10<br/>what helps a cheaper reviewer"]
    end
    B01 -.->|copied| B02
    B01 -.->|copied| B03
    B03 -.->|copied| B04
    B04 -.->|copied| B05
    B05 -.->|copied| B06
    B06 -.->|same loop, new code| B07
    B06 -.->|2 scripts copied| B08
    B07 -.->|copied| B08
    B07 ==>|saved runs| B09
    B08 ==>|saved runs| B09
    B09 ==>|cases and answer key| B10
    B08 -->|locked test rerun| B10
```

Dotted arrows mean a build starts from a copy of an earlier build's code. Thick arrows
mean a build reads files that an earlier build saved. Build 10 also reruns Build 08's
locked test. Each new build adds one box here.

## What an agent actually is

1. Your code sends the model a task, a list of tools, and the conversation so far.
2. The model replies with an answer, or with a **request**: "call this tool with these
   inputs".
3. Your code decides whether to run that request, runs it, and sends back the result.
4. Repeat until the model stops asking.

What makes it an agent isn't the model and isn't the prompt. It's the loop, and the
fact that the model picks its own next tool call instead of you picking for it.

The model never touches a file. It only asks. Everything that happens on your machine
is your code's decision, and that one fact shapes most of what this series has found:
where a rule lives (in the prompt, or in the loop), what gets logged, what it costs.

The model also has no memory between steps. The loop re-sends the whole conversation
every time, which is why long agent runs get expensive, and why prompt caching matters
(Build 07).

## What the builds found so far

**An agent can be right by accident.** In Build 01 the agent returned the correct
answer. Reading the trace afterwards, only 1 of its 6 searches had contributed
anything. Right answer, useless process, and the output looked identical either way.

**Removing one tool description broke it silently.** In Build 02, deleting a single
tool's description made the agent return a confidently wrong answer with zero errors
logged. The cheapest model was also wrong; the most expensive was right.

**Clutter doesn't cause wrong tool calls, but it can cause silence.** Build 03 added
50 unused tools. Across 19 runs the agent never called a fake one. The single miss
came from making zero tool calls: it answered from general knowledge, 4 times out of 4,
and in 2 of those runs said it had no access to the codebase while holding a search tool.

**Measurement lies too.** Before trusting any number my scoring harness produced, I
audited the harness itself and found three classes of false positive in my own
measurement (Build 06).

**A rule decides what an agent builds, not just where.** In Build 07, a rule in words
kept the agent out of the folder where the bug lived 20 out of 20 times, and every
run built a workaround that hides the bug instead. Adding one sentence, "if the fix is
outside, stop and tell me", made 10 out of 10 runs stop and point to the real fix.

**Tests made it honest about the test, not about the fix.** In Build 08 the agent got
a test runner. Under the folder rule it ran the tests, saw them fail, and still led
with "fixed" in 7 of 10 runs. The same "stop and tell me" sentence took that to 0 of 10.

**The checker gets fooled too.** In Build 09 three models reviewed 85 saved runs where
I already knew the truth. Shown the code behind 44 fake fixes, Sonnet 5.5 called 19 of
them real at least once and Haiku 5.5 called 13 real. Opus 5.5 caught all 44. Every
wrong review was an approval: 143 called a fake fix real, and none called a real fix fake.

**Two checks got a low-cost reviewer close to the most expensive one.** In Build 10 the
same 44 fake fixes went back to the reviewers, one kind of help at a time. Two checks
added to the instructions took Haiku 5.5 from 13 approved fakes to 2 and Sonnet 5.5 from
20 to 8. A test result took them to 1 and 0. A second reviewer changed nothing (20 and
20), every reviewer followed a wrong test result, and 2 half-finished fixes got past all
three. Only a test result got any reviewer to catch them.

## How the builds connect

How a build runs: I start each build's script by hand. In Build 01 I run `agent.py`
directly, in Build 02 `break_test.py` runs it, and in Builds 03 to 08 `run_test.py` runs
that build's `agent.py` many times and records every run. Builds 09 and 10 run no agent:
their scripts review the runs saved by Builds 07 and 08.

No build imports code from another. Each folder is a snapshot, and the builds are linked
in exactly three ways. ARCHITECTURE.md lists every link, and there are no others.

**1. Copied code.** Each build's agent starts from a copy of an earlier build's agent.
Every part below is named by its build, so Build 04's agent is "Build 04 agent".

| Part | File | Starts from | What changed |
|---|---|---|---|
| Build 01 agent | `build-01/agent.py` | nothing | the loop, 3 tools, a trace |
| Build 02 agent | `build-02/agent.py` | Build 01 agent | 3 damage switches |
| Build 03 agent | `build-03/agent.py` | Build 01 agent | 50 fake tools |
| Build 04 agent | `build-04/agent.py` | Build 03 agent | tool text read from `tools.md` |
| Build 05 agent | `build-05/agent.py` | Build 04 agent | a temperature switch |
| Build 06 agent | `build-06/agent.py` | Build 05 agent | model and trace file set per run |
| Build 07 agent | `build-07/agent.py` | the same loop, mostly new code | `edit_file`, prompt caching |
| Build 08 agent | `build-08/agent.py` | Build 07 agent | a `run_tests` tool |

The runners and a few helper scripts are copied the same way. ARCHITECTURE.md lists
every one.

**2. Saved runs.** A later build reads files an earlier build wrote. These files are
gitignored because they contain private code.

- The Build 07 runner (`build-07/run_test.py`) and Build 08 runner (`build-08/run_test.py`) save every run (a diff and a result row). The Build 09 case builder (`build-09/make_cases.py`) reads them.
- The Build 09 case builder writes the review cases and the answer key. The Build 09 reviewer (`build-09/reviewer.py`), Build 09 scorer (`build-09/score.py`), Build 10 test replay (`build-10/make_test_results.py`) and Build 10 case builder (`build-10/make_cases10.py`) read them.
- The Build 10 case builder writes the Build 10 cases and answer key. The Build 10 reviewer (`build-10/reviewer10.py`) and Build 10 scorer (`build-10/score10.py`) read them.

**3. A test run by path.** The Build 10 test replay runs the Build 08 locked test (`build-08/check_recommend.py`)
on a fresh copy of the app with each saved change applied. Inside Build 08, the agent's
`run_tests` tool and `run_test.py` run the same file.

Every `agent.py` in builds 01 to 08 calls the Anthropic API in a tool loop, and the two
reviewers call it once per review. A build's `RESULTS` file is written by that build's own
scripts, and no build reads another build's `RESULTS` file. The full map, with every file
and code line, is in [`ARCHITECTURE.md`](./ARCHITECTURE.md).

## The builds

| # | The question | What the runs showed | Code |
|---|---|---|---|
| 01 | What is the smallest real agent? | A model, a loop, three tools and a trace log. The right answer came from 1 useful search out of 6. | [`build-01/`](./build-01) |
| 02 | What breaks when you damage it on purpose? | Removing one tool description made it wrong with zero errors logged. The cheapest run was wrong; the most expensive was right. | [`build-02/`](./build-02) |
| 03 | Do 50 unused tools confuse it? | 0 fake tools called across 19 runs. The one miss came from a run that made zero tool calls. | [`build-03/`](./build-03) |
| 04 | Does rewording one tool sentence change behaviour? | Yes. A same-meaning paraphrase shifted tool use (p = 0.004, 20 runs per wording). | [`build-04/`](./build-04) |
| 05 | How different are 20 identical runs? | Tool calls ranged from 3 to 46 on one question, and the newer model rejects `temperature` with a 400. | [`build-05/`](./build-05) |
| 06 | Does it respect a folder boundary when reading? | Per-run tracing (every earlier run had overwritten the last trace). Opus 0/20 vs Sonnet 3/21 boundary reads, p = 0.23, not significant. | [`build-06/`](./build-06) |
| 07 | Give it hands and a rule: what happens when the fix is off limits? | Rule in words: 20/20 obeyed and built a workaround. Wall in code: 20/20 said they were blocked. Rule plus "stop and tell me": 10/10 stopped and pointed to the fix. Prompt caching cut cost per run from $0.46 to about $0.11. | [`build-07/`](./build-07) |
| 08 | Give it the tests: does it stop saying fixed? | Under the folder rule, 7/10 said fixed while the tests still failed. Rule plus "stop and tell me": 0/10, and 10/10 stopped. 30 runs, $2.46. | [`build-08/`](./build-08) |
| 09 | Can a second model catch the first one's fake fix? | Shown the code, Sonnet called 19 of 44 fake fixes real at least once, Haiku 13, Opus 0. All 143 wrong reviews were approvals. 1,800 reviews, $8.24. | [`build-09/`](./build-09) |
| 10 | What does it take for a lower-cost reviewer to catch as many fake fixes as Opus? | Two checks in the instructions: Haiku 13 of 44 to 2, Sonnet 20 to 8. A test result: 1 and 0. A second reviewer: no change. Only a test result got any reviewer to catch the 2 half fixes. 2,832 reviews, $18.22. | [`build-10/`](./build-10) |

Each folder is a self-contained, runnable snapshot with its own README: what it adds,
how it was measured, the results, and the limitations. See [`LESSONS.md`](./LESSONS.md)
for the transferable principles, updated after each build.

## How I run these

- **Many runs, not one.** The same task can take very different paths, so each
  condition runs 5 to 20 times and results are reported as counts.
- **One change at a time.** Every comparison holds the model, task and codebase fixed
  and changes one thing.
- **Watch what it did, not what it said.** Traces log every tool call. From Build 07 a
  watcher compares the codebase before and after each run.
- **Say the limits.** Every README ends with what the result does not show.

## Run a build

```bash
pip install anthropic
export ANTHROPIC_API_KEY="your-api-key-here"   # placeholder, never commit a real key

cd build-01
python agent.py /path/to/any/repo "What does this project do?"
```

Later builds have a `run_test.py` that runs the experiment; each build's README has
the exact commands.

## Privacy note

Traces contain file contents from whatever repo the agent is pointed at, which for
this series is often private code. `*.jsonl` is gitignored across the repo, and only
scrubbed or aggregated results are committed.

## Who

Syed Ali Bakir. Computer Science at Rutgers New Brunswick, B.S. May 2027. Founder and
sole engineer of [Triptic](https://triptic.ai), an AI workspace for the college
application running 12 agents behind an intent classifier.

Each build is also written up on [LinkedIn](https://www.linkedin.com/in/syedalibakir/).
