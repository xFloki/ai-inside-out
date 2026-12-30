# A loop that runs without you

> Module 15, AI engineering day to day · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/a-loop-that-runs-without-you/)

A program reads prices from shop pages. When a page changes, a model writes new rules for it, plain
code checks them, and a person finds the result in the morning. The code runs one night with 24 alarms
and compares what the loop believed with the truth.

## What is here

| File | What it does |
|---|---|
| `night.py` | The 24 alarms: invented shops, pages and prices, with the truth for each |
| `page.py` | A small HTML reader and the selectors a rule may use |
| `loop.py` | The prompt, the checks, the repair with its attempts, and the night with breaker, budget, off switch and log |
| `record.py` | Asks a local model and saves its replies in `recorded/replies.json` |
| `play.py` | Plays the recorded night and counts right, wrong, handed over and calls |
| `night.yml` | An example of a scheduled workflow for GitHub Actions |
| `export.py` | Writes the page's data to `web/public/data/m15_ai_engineering/l04_a_loop_that_runs_without_you/` |
| `test_loop.py` | The reader, the checks, every limit of the loop, and the claims on the page |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play                 # demo
uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play fields others   # other checks, `fields` first
uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.export               # regenerate the page's data
uv run pytest lessons/m15_ai_engineering/l04_a_loop_that_runs_without_you                         # tests
```

The end of the demo's output. The breaker is on, so it needs 36 calls and not the 45 of the page's table:

```text
05:50  Spielhaus         1 calls  proposed
06:20  Red Tag           3 calls  handed over: The price is now 24.90. Yesterday it was 49.90.
06:45  Fox Paw           1 calls  proposed
{'right': 13, 'wrong': 2, 'person': 9, 'calls': 36}
```

## How it works

An alarm carries the new page and yesterday's name and price. `repair` sends them to the model with the
old rules, and gets two CSS selectors back. `judge` runs the checks in order: do the rules find
something, do they work on two more pages of the shop, and is the result close to yesterday's? The
message of the first check that fails goes back to the model, up to `max_attempts` times. If all pass,
the repair is proposed. It is never used by itself.

`run_night` handles the alarms in order and looks at the whole night. More than three alarms in ten
minutes stop it from asking the model, `max_calls` limits the night, and a file works as the off switch.

**Where the numbers come from.** Gemma 4 E4B (4-bit, llama.cpp) on a CPU, always taking the most likely
token, about 7 seconds per reply. Each reply is saved under a fingerprint of the conversation, so a
changed prompt or message needs a new recording. The shops were written for this lesson, some of them
to be hard, so the shares say nothing about real shops.

## Go deeper

- [Eliminating toil](https://sre.google/workbook/eliminating-toil/), in The Site Reliability Workbook (Google).
- [Run Claude Code programmatically](https://code.claude.com/docs/en/headless), the documentation of `claude -p`.
