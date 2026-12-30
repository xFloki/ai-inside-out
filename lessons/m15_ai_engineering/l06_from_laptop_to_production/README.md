# From laptop to production

> Module 15, AI engineering day to day · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/from-laptop-to-production/)

How a program that calls a model is tested, packaged, released and watched.

A small service that calls a model, and everything around it that a program needs before other
people use it: tests with no model, a container, a gate with the real model, a pipeline, notes on
every request and an alarm. Four changes and a swapped model show what each part catches.

## What is here

| File | What it does |
|---|---|
| `app.py`, `prompt.txt` | The service: `POST /route` sorts a help desk message. Standard library only |
| `test_app.py` | Unit and integration tests of the service, with a stand-in for the model |
| `Dockerfile` | Packs the service. 43 MB to download, 176 MB on disk |
| `gate.py`, `traffic.py` | 32 messages with known answers for the running container, and a day of traffic |
| `ship.yml` | The same steps as a GitHub Actions workflow. An example: it does not run in this repository |
| `changes.py` | Makes four edits in a copy and sends each through the gates, or runs them on the app as it is. Writes `recorded/gates.json` |
| `live.py`, `monitor.py` | Sends the day of traffic, and finds the moment when the alarm rings |
| `with_langfuse.py` | The same service with its notes sent to Langfuse |
| `export.py` | Writes the data the page shows to `web/public/data/m15_ai_engineering/l06_from_laptop_to_production/` |
| `test_production.py` | Tests of the gate, the alarm, the workflow and the recordings |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.monitor      # demo, no model
uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.export       # regenerate the page's data
uv run pytest lessons/m15_ai_engineering/l06_from_laptop_to_production                 # tests
```

Expected output of the demo:

```text
alarm at message 147: over 20% of the last 20 went to a person
  qwen3-0.6b  ok               {"queue": "account", "order": null}
  qwen3-0.6b  ok               {"queue": "account", "order": null}
  qwen3-0.6b  invented number  {"queue": "technical", "order": "91827"}
```

### With Docker and a real model

You need Docker and any model server that speaks the OpenAI protocol at port 8081. The recordings
used `llama-server` from llama.cpp (build b13810) with the official Q8_0 files of Qwen3, on 4 CPU
cores, on 30 December 2026:

```bash
llama-server -m Qwen3-1.7B-Q8_0.gguf --port 8081 --reasoning off --alias qwen3-1.7b

export MODEL_URL=http://localhost:8081
uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.changes      # about 3 minutes

docker build -t desk lessons/m15_ai_engineering/l06_from_laptop_to_production
docker run -d --name desk --network host -e MODEL_URL desk
curl localhost:8000/route -d '{"message": "Where is order 58231?"}'
```

`--network host` lets the container reach a server on the same computer. With Docker Desktop, use
`-p 8000:8000 -e MODEL_URL=http://host.docker.internal:8081` in its place. `live.py` says how the
240 messages were recorded: stop the model server after the first 120 and start the 0.6B model at
the same port. The gates for the smaller model are recorded with `changes "smaller model"`.

## How it works

`route` takes the message and a function that asks the model. The tests pass a function that always
gives the same answer, so they check what the code does with good and bad answers in about a second.
`check` needs no right answer: it looks at whether the reply can be read, whether the queue exists
and whether the order number is in the message. If not, a person gets the message.

The result of `route` is printed as one line of JSON, with the model that answered and the time.
`monitor.py` reads those lines, takes the share of the last 20 that went to a person, and rings when
it is above 20%.

What was measured: with Qwen3-1.7B, 106 of 120 messages came back right and none went to a person.
After the swap to Qwen3-0.6B, 61 of 120 were right, 29 went to a person, and 30 wrong answers passed
the check, up from 14. The typical reply went from 1,034 ms to 508 ms. The gate, run by hand
after the swap, gives 15 of 32 where 28 are needed.

What was not: the workflow was checked with `actionlint` and its commands were run by hand, but it
never ran on GitHub. The traces were sent to a Langfuse server on the same machine (4.107, library
5.4.0), not to its cloud. Models running on several cores can change an answer or two from one run
to the next, so your scores may differ slightly.

## Go deeper

- Docker, [Building best practices](https://docs.docker.com/build/building/best-practices/).
- Langfuse, [SDK overview](https://langfuse.com/docs/observability/sdk/overview.md) and
  [Monitors and alerts](https://langfuse.com/changelog/2026-06-19-monitors).
