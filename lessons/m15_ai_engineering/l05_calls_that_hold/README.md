# Calls that hold

> Module 15, AI engineering day to day · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/calls-that-hold/)

What to do when a model is slow, busy or down, and how to know and limit what each task costs.

## What is here

| File                        | What it does                                                                                                 |
| --------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `calls.py`                  | Which failures deserve another try, how long to wait, and the loop with its two limits: tries and a deadline |
| `storm.py`                  | 40 requests against a service that accepts two per second, with five ways to come back                       |
| `budget.py`                 | The price of a call, a cap that is checked before the call, and the bill of a night                          |
| `with_sdk.py`               | The same with the official `anthropic` library: its own retries, and a batch                                 |
| `recorded/agent_calls.json` | The tokens of every model call in 22 tasks of a real agent (see below)                                       |
| `demo.py`                   | Prints the main numbers of the page                                                                          |
| `export.py`                 | Writes the data the page shows to `web/public/data/m15_ai_engineering/l05_calls_that_hold/`                  |
| `test_calls_that_hold.py`   | Tests of all of it. The library runs against a stand-in for the network, so nothing is paid                  |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l05_calls_that_hold.demo     # demo
uv run python -m lessons.m15_ai_engineering.l05_calls_that_hold.export   # regenerate the page's data
uv run pytest lessons/m15_ai_engineering/l05_calls_that_hold             # tests
```

Expected output of the demo:

```text
40 requests at once, 2 per second allowed, 6 tries each
try again          answered  sent  last at   mean answered, 200 runs
at once                   5   220    0.5 s       5.0
after 1 s                15   200    5.5 s      15.0
doubling                 22   188   31.5 s      22.0
doubling, random         37   182   22.6 s      37.3
no hurry                 40    40   19.5 s      40.0

22 recorded agent tasks at the price of Claude Opus 5.6
cap per task     spent  stopped  right answers kept
$0.02            $0.22       22             0 of 13
$0.04            $0.62       16             4 of 13
$0.06            $0.91        7            10 of 13
$0.08            $1.04        4            12 of 13
$0.10            $1.11        2            13 of 13

A night of 1,000 messages with Claude Opus 5.6
as is           $15.80
batch           $7.90
cache           $4.41
batch + cache   $2.21
  98% hits      $2.34
  30% hits      $7.24
```

## How it works

`call` sends a request and looks at what comes back. A failure that would repeat itself, such as a
malformed request or a spent monthly limit, ends it at once. For the others it waits and tries
again, until the tries or the deadline run out. The wait before the next try is

```text
wait = retry-after + random(0, min(30, 2 ** attempt))
```

`storm.py` shows why the random part matters. The service is a token bucket: four coins at most, two
new ones per second. When 40 refused requests follow the same rule they return in the same instant,
and each wave wins four coins at most. With a random wait they arrive spread out. A pacer, which
sends one request every half second, is better than both: nothing is refused.

`Budget.allows` adds the worst case of the next call, its prompt plus `max_tokens`, to what the task
has already spent. If that passes the cap, the call is not sent. So a task stays under
its cap, as long as the prompt is counted well and every try is paid for, the ones without a reply
included.

**Where the recording comes from.** The 22 tasks are the test questions of the research agent in
`m13_capstones/c02_research_agent`, in the version before its repairs, run with Qwen3-1.7B
(Apache 2.0) on a CPU. Only the token counts, the output limit and whether the answer was right were
kept. The dollars are what those tokens would cost with Claude Opus 5.6, at the prices read on
30 December 2026. Another model would write other tokens. The night of 1,000 messages is made up.

## Go deeper

- Marc Brooker, [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/), AWS Architecture Blog, 2015.
- [Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter), Amazon Builders' Library.
- Anthropic, [Rate limits](https://platform.claude.com/docs/en/api/rate-limits) and [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing), read on 30 December 2026.
- OpenAI, [Batch API](https://developers.openai.com/api/docs/guides/batch), read on 30 December 2026.
