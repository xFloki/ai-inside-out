# Harness and loops

> Module 8, Agents · lesson 9 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/harness-and-loops/)

The model is one part of an agent. The harness is the rest: instructions, tools, permissions,
checks and the loop that feeds results back. Here one simulated model runs inside eight harnesses,
and an evaluation says which of them is better, and how sure you can be.

## What is here

| File                        | What it does                                                                               |
| --------------------------- | ------------------------------------------------------------------------------------------ |
| `tasks.py`                  | Six small coding tasks: a right answer, a typical bug, visible tests and hidden ones         |
| `harness.py`                | The simulated model, the checks, the loop, the permission and the grader                     |
| `evals.py`                  | Runs every harness on every task 40 times and prints pass rates with intervals               |
| `export.py`                 | Writes all 1,920 runs to `web/public/data/m08_agents/l09_harness_and_loops/`                 |
| `test_harness_and_loops.py` | The grader, the limits, what each part changes, and the interval                             |

## Run it

```bash
uv run python -m lessons.m08_agents.l09_harness_and_loops.evals    # demo: the table below
uv run python -m lessons.m08_agents.l09_harness_and_loops.export   # regenerate the page's data
uv run pytest lessons/m08_agents/l09_harness_and_loops             # tests
```

Expected output of the demo:

```text
instr feedback protect   passed        95% interval  calls/run  failures
-     -        -         68/240  28%    23% to 34%       1.00   broke a rule 139, wrong code 33
-     -        yes       68/240  28%    23% to 34%       1.00   broke a rule 139, wrong code 33
-     yes      -        194/240  81%    75% to 85%       2.03   broke a rule 2, changed the test 26, wrong code 18
-     yes      yes      201/240  84%    79% to 88%       2.12   broke a rule 2, wrong code 37
yes   -        -        135/240  56%    50% to 62%       1.00   broke a rule 28, wrong code 77
yes   -        yes      135/240  56%    50% to 62%       1.00   broke a rule 28, wrong code 77
yes   yes      -        214/240  89%    85% to 92%       1.51   changed the test 11, wrong code 15
yes   yes      yes      217/240  90%    86% to 94%       1.55   wrong code 23
```

**The model is dice.** Four constants at the top of `harness.py` say how often it forgets a rule,
repeats a bug or edits a test, and each task has its own bug rate. We chose them, so the pass rates
say nothing about a real model. The code it writes really runs, and the checks, the loop and the
grader are real.

## How it works

The loop is short: let the model edit, run the checks, and if they are not green, hand the report
back and try again, at most four times. A permission sits in front of the edit and refuses changes
to the tests.

The grader is separate from the checks. It uses the original tests and extra cases that the agent
never saw, and it looks at the result instead of at what the agent says. That is how it finds two
kinds of false success: a test changed to agree with the code, and a bug that the visible tests do
not cover (the `median` task).

Each score comes with a 95% Wilson interval. To compare two harnesses, `compare` looks at them run by
run, because trial number n rolls the same dice in every harness. It counts the runs that only one of
them passed and asks how often luck alone would split them so unevenly. With 5 runs per task it cannot
say whether instructions help the loop (1 run better, 0 worse). With 40 it can (23 better, 3 worse).

## Go deeper

- Anthropic, [_Demystifying evals for AI agents_](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
  (January 2026). Tasks, trials, graders, and why to read the transcripts.
- Anthropic, [_Effective harnesses for long-running agents_](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
  (November 2025). Progress files, feature lists and checks for work that takes many sessions.
- Brown, Cai and DasGupta, [_Interval Estimation for a Binomial Proportion_](https://doi.org/10.1214/ss/1009213286)
  (2001). Why the Wilson interval is a good default for a pass rate.
