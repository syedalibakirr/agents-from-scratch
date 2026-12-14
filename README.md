# Agents From Scratch

**30 AI agents, built by hand, in public.** No LangChain, no CrewAI, no agent
framework. A model, a loop, a few tools, and a trace of everything it did.

Every build asks one question about how agents really behave, answers it by running
the agent many times against a real codebase, and ships with its runs, its numbers,
and the failures. Nothing here is a claim you have to take on trust.

`10 of 30 builds shipped` · `Python + the Anthropic API` · `every number comes from a trace`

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

No build imports another. Builds 02 to 06 start from a copy of an earlier
build's `agent.py`, and Build 08 starts from Build 07's. Builds 07 and 08 run the
agent on a fresh private copy of the app and save each run's diff and result row.
Build 09 turns those 85 saved runs into review cases and an answer key. Build 10
reuses them, reruns Build 08's test (`check_recommend.py`) on each saved change, and
reviews 59 of them. Private files stay in `_private/` (gitignored), and the
`make_public_*.py` scripts write the public copies. Full map:
[`ARCHITECTURE.md`](./ARCHITECTURE.md).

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
