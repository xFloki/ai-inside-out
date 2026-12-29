# The agent loop

> Module 8, Agents · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/agent-loop/)

An agent is a model, tools and a loop. This lesson builds one from scratch (the loop itself is
under 30 lines) and then watches real runs of it, the good ones and the bad ones.

![An agent finds the price of a helmet: the model writes a thought and an action, code runs the tool, and the observation joins the transcript](../../../web/public/media/m08_agents/l01_agent_loop/agent-trace.gif)

## What is here

| File                 | What it does                                                                                   |
| -------------------- | ---------------------------------------------------------------------------------------------- |
| `agent_loop.py`      | The prompt, the parser for the model's text, the loop, and a small bike shop to work in        |
| `record.py`          | Runs five tasks with Qwen3-1.7B on a CPU and saves every step                                  |
| `recordings.json`    | The result of `record.py`, committed so nothing here needs a model to run                      |
| `export.py`          | Replays the recording against the code and writes `web/public/data/m08_agents/l01_agent_loop/` |
| `test_agent_loop.py` | Tests: parsing, tool errors as observations, the step limit, the recording replay              |

## Run it

```bash
uv run python -m lessons.m08_agents.l01_agent_loop.agent_loop     # demo, scripted model
uv run python -m lessons.m08_agents.l01_agent_loop.export         # regenerate the page's data
uv run pytest lessons/m08_agents/l01_agent_loop                   # tests
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \
  uv run python -m lessons.m08_agents.l01_agent_loop.agent_loop   # same task, real model on your CPU
```

The last command downloads the model the first time, about 4 GB. Qwen3-1.7B is published under the
Apache 2.0 license.

Expected output of the demo:

```text
model: scripted
task:  How much money did the shop take in March?

step 1  (377 tokens read)
  thought:     I do not know which files exist yet.
  action:      list_files({})
  observation: 'README.md\nnotes.md\norders/april.csv\norders/march.csv\nprices.json'
step 2  (416 tokens read)
  thought:     March orders are in orders/march.csv.
  action:      read_file({"path": "orders/march.csv"})
  observation: 'date,product,quantity\n2026-03-02,helmet,2\n2026-03-09,bell,5\n2026-03-17,lock,1\n2026-03-28,helmet,1'
step 3  (471 tokens read)
  thought:     3 helmets, 5 bells and 1 lock were sold. I need their prices.
  action:      read_file({"path": "prices.json"})
  observation: '{"helmet": 45, "bell": 8, "lock": 25, "pump": 19}'
step 4  (519 tokens read)
  thought:     Helmet 45, bell 8, lock 25.
  action:      calculate({"expression": "3 * 45 + 5 * 8 + 1 * 25"})
  observation: '200'
step 5  (551 tokens read)
  thought:     The total is 200 euros.

outcome: answered
answer:  The shop took 200 euros in March.
```

The scripted model estimates its token counts (characters divided by 4). The counts on the page are
real ones, from the model's tokenizer.

## How it works

The agent follows the ReAct pattern in plain text. The system prompt lists the tools and fixes a
format: a `Thought:` line, then either `Action:` and `Action Input:` (a JSON object), or
`Final Answer:`. The prompt ends with one worked example that shows the format in use.

`run_agent` repeats three moves. It asks the model for the next step, with `Observation:` as a stop
sequence so the model cannot invent the tool's reply. `parse_step` reads the thought and the action
out of the text. `act` runs the tool and returns its output, or an error message, as the
observation. The step and its observation are appended to the conversation, and the loop goes
around again until the model writes a final answer or `max_steps` runs out.

Nothing else is going on: the "memory" of the agent is the growing transcript, which is why the
tokens read per step climb in the output above, and the "decision" is the model's next piece of
text.

Each task was run once and is kept as it happened. Two of five are correct. One prices a helmet as a
pump and reports 174 instead of 200. One answers a different question from the one asked and never
reads the note that holds the answer. One lists the files four times, then breaks the format on its
eighth and last step. The page plays each of them step by step.

## Go deeper

- Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models" (2022),
  [arXiv:2210.03629](https://arxiv.org/abs/2210.03629).
- Schluntz and Zhang, "Building effective agents" (Anthropic, 2024),
  [anthropic.com/engineering/building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents).
