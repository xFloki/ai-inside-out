# Agent patterns

> Module 8, Agents · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/patterns/)

The five workflow patterns, each as one short function: prompt chaining, routing, parallelization,
orchestrator-workers and evaluator-optimizer. You will see what each one fixes in code, what it
leaves to the model, and what it costs in calls, tokens and time.

## What is here

| File               | What it does                                                                               |
| ------------------ | ------------------------------------------------------------------------------------------ |
| `patterns.py`      | The five patterns (parallelization in its two forms), written against the `LLM` interface  |
| `tracing.py`       | `TracingLLM`: records every model call and every decision in code, with a simulated clock  |
| `tasks.py`         | The inputs each pattern runs on and the scripted model that answers them                   |
| `async_sections.py` | Sectioning on a hosted model: real concurrency with `asyncio.gather` |
| `demo.py`          | Runs every pattern on every input and prints what each run cost                            |
| `export.py`        | Writes the diagrams and recorded runs to `web/public/data/m08_agents/l04_patterns/`        |
| `test_patterns.py` | The control flow of each pattern, the clock on hand-computed numbers, reproducible export  |

## Run it

```bash
uv run python -m lessons.m08_agents.l04_patterns.demo     # demo
uv run python -m lessons.m08_agents.l04_patterns.export   # regenerate the page's data
uv run pytest lessons/m08_agents/l04_patterns             # tests
```

Expected output of the demo:

```text
pattern      input      calls tokens seconds  outcome
chain        clear          3    215    2.98  passed the gate
chain        vague          1     46    0.76  stopped at the gate
route        charge         2    103    1.42  routed to billing
route        crash          2    110    1.52  routed to technical
route        discount       2     69    1.16  routed to general
sections     find_user      3    208    0.88  3 reviews joined
sections     load_tags      3    219    0.84  3 reviews joined
vote         spam           3    122    0.42  3 of 3 voted to hide
vote         insult         3    108    0.42  2 of 3 voted to hide
vote         harsh          3    110    0.42  1 of 3 voted to hide
orchestrate  faq            4    294    2.64  2 workers
orchestrate  guide          6    504    3.50  4 workers
evaluate     dark_mode      2     81    1.06  accepted in round 1
evaluate     offline        6    392    3.94  accepted in round 3
evaluate     encryption     6    321    3.44  not accepted after 3 rounds

seconds are simulated: 0.4 s per call plus 0.02 s per output token.
```

The model is scripted, so the run is reproducible and needs no download. The wiring is real: set
`AIO_LLM=local` (or `openai`, `anthropic`) and the same functions run on a real model.

## How it works

A workflow is a set of model calls connected by ordinary code. The model writes text; your code
decides which call comes next. The patterns differ in how much of that decision they hand back to
the model.

- **Chaining** fixes everything: the steps, their order, and a gate (a plain function) that can
  stop early. The vague changelog fails the gate after 1 call instead of paying for 3.
- **Routing** lets the model pick one branch among the ones you wrote. When it answers with a
  label you never defined (`sales`), the code falls back instead of crashing.
- **Parallelization** runs calls that do not need each other at the same time, as sections of one
  job or as votes on one question. The tokens are the same as running them in a row. The time is
  not: three reviews take 0.88 simulated seconds instead of 2.44.
- **Orchestrator-workers** lets the model decide how many workers run and what each one does: 2
  for the FAQ entry, 4 for the migration guide.
- **Evaluator-optimizer** lets a second call decide when the work is good enough, and keeps a cap
  on the rounds in code, which the encryption tagline needs.

The simulated clock makes the trade-off countable. A call takes

```text
seconds = 0.4 + 0.02 × output_tokens
```

Sequential calls add up, and a parallel group ends when its slowest call ends.

## Go deeper

- Erik Schluntz and Barry Zhang, [_Building effective agents_](https://www.anthropic.com/engineering/building-effective-agents)
  (Anthropic, 2024). The source of this taxonomy, with advice on when each pattern fits and when
  one well-written call is enough.
- Yao et al., [_ReAct: Synergizing Reasoning and Acting in Language Models_](https://arxiv.org/abs/2210.03629)
  (2022). The agent loop that the fixed patterns stop short of.
- Wang et al., [_Self-Consistency Improves Chain of Thought Reasoning in Language Models_](https://arxiv.org/abs/2203.11171)
  (2022). Voting over several samples of one model.
- Madaan et al., [_Self-Refine: Iterative Refinement with Self-Feedback_](https://arxiv.org/abs/2303.17651)
  (2023). The evaluator-optimizer loop, studied on seven tasks.
