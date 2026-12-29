# Observability and guardrails

> Module 12, Production and responsibility · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/production-and-responsibility/observability-and-guardrails/)

An AI app can give wrong answers without a single error. This lesson traces a small support
assistant step by step, measures how often it is wrong, and puts guards on what goes in and out.

## What is here

| File                | What it does                                                                                                    |
| ------------------- | --------------------------------------------------------------------------------------------------------------- |
| `tracer.py`         | A tracer from scratch: nested, timed spans with attributes                                                      |
| `guards.py`         | Input guard (emails, card numbers) and output guard (support by the sources)                                    |
| `app.py`            | The support assistant of an invented game, with every step in a span                                            |
| `questions.py`      | Forty questions, what the help pages say, and a verdict on each recorded answer                                 |
| `record.py`         | Runs the assistant with a real model and writes `recording.json`                                                |
| `evaluate.py`       | Error rate with its margin, and what each guard threshold would block                                           |
| `with_libraries.py` | The model span with OpenTelemetry's names                                                                       |
| `export.py`         | Writes the page's data to `web/public/data/m12_production_and_responsibility/l02_observability_and_guardrails/` |

## Run it

```bash
uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.evaluate   # demo
uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.export     # regenerate the page's data
uv run pytest lessons/m12_production_and_responsibility/l02_observability_and_guardrails      # tests
uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.record     # optional: record again
```

`record.py` downloads `Qwen/Qwen3-0.6B` (Apache-2.0) and `sentence-transformers/all-MiniLM-L6-v2`
(Apache-2.0) and takes about two minutes on 4 CPU cores. If you record again, the verdicts in
`questions.py` have to be made again too: they judge the recorded answers.

Expected output of the demo:

```text
How many days do I have to ask for a refund?
request            |########################################|    2379 ms
  input guard      |#                                       |       0 ms
  retrieve         |#                                       |       9 ms
    embed          |#                                       |       8 ms
    search         |#                                       |       0 ms
  model            |########################################|    2370 ms
  output guard     |                                       #|       0 ms
search: ['refunds-2024', 'refunds']
answer: You have 30 days from the purchase to ask for a refund.
truth:  14 days. The page from 2024 with 30 days is out of date.

21 of 40 wrong: 52%, give or take 15%
threshold   wrong blocked   wrong sent   right blocked   right sent
      0.0               0           21               0           19
      0.3               6           15               1           18
      0.5               9           12               1           18
      0.7              14            7               3           16
      0.9              18            3              10            9
```

## How it works

`Tracer.span` is a context manager. It appends a `Span` when a block starts, uses the innermost
open span as its parent, and fills in the end time when the block ends, also when it ends with an
exception. The tree of spans is the trace.

The output guard computes

```text
support = (content words of the answer that appear in the sources) / (content words of the answer)
```

and compares it with a threshold. It is fast, it needs no model, and it is easy to fool: an answer
that turns a source around uses the same words. In the recording two wrong answers have a support
of 1, so no threshold separates right from wrong.

The help pages hold one planted problem, an outdated refund policy that nobody deleted. The search
ranks it first and the model repeats it. `record.py` also asks the question again without that page,
and the answer is right.

## Go deeper

- Benjamin Sigelman et al., [_Dapper, a Large-Scale Distributed Systems Tracing Infrastructure_](https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/) (2010)
- OpenTelemetry, [_Generative AI attributes_](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/registry/README.md)
- NVIDIA, [_Rail types_](https://docs.nvidia.com/nemo/guardrails/about-nemo-guardrails-library/rail-types.md), NeMo Guardrails documentation
