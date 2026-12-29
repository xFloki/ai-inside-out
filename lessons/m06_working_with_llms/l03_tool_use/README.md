# Tool use

> Module 6, Working with LLMs · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/working-with-llms/tool-use/)

Function calling as a loop of structured messages: the model never runs anything, it writes a
request, and your code decides what happens next.

## What is here

| File               | What it does                                                                                       |
| ------------------ | -------------------------------------------------------------------------------------------------- |
| `tool_use.py`      | A tool from a Python function, argument validation, safe execution, and the loop that ties them    |
| `record.py`        | Runs seven questions through Qwen3-1.7B on a CPU and saves every prompt and raw output             |
| `recordings.json`  | The result of `record.py`, committed so nothing here needs a model to run                          |
| `export.py`        | Checks the recording against the code and writes `web/public/data/m06_working_with_llms/l03_tool_use/` |
| `test_tool_use.py` | Tests: schemas from type hints, validation errors, the loop, its turn limit, the recording replay   |

## Run it

```bash
uv run python -m lessons.m06_working_with_llms.l03_tool_use.tool_use     # demo, scripted model
uv run python -m lessons.m06_working_with_llms.l03_tool_use.export       # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l03_tool_use                 # tests
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \
  uv run python -m lessons.m06_working_with_llms.l03_tool_use.tool_use   # same demo, real model on your CPU
```

With the real model, expect a refusal and no tool call: Qwen3-1.7B misses the call on this question.
The page shows that run ("Missed call") next to a clearer wording that works.

Expected output of the demo with the scripted model:

```text
model: scripted

The model is shown these tool descriptions:
  {"type": "object", "properties": {"city": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}}, "required": ["city"]} <- get_weather
  {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]} <- calculate

   system : You are a concise assistant. Use the tools when they help. Answer in one sentence.
     user : How many degrees warmer is Cairo than Oslo right now?
assistant → call get_weather({"city": "Cairo"})  [call_1]
assistant → call get_weather({"city": "Oslo"})  [call_2]
     tool ← {"city": "Cairo", "temperature": 31, "unit": "celsius", "sky": "clear"}  [call_1]
     tool ← {"city": "Oslo", "temperature": -4, "unit": "celsius", "sky": "snow"}  [call_2]
assistant → call calculate({"expression": "31 - -4"})  [call_3]
     tool ← {"expression": "31 - -4", "result": 35}  [call_3]
assistant : Cairo is 35 °C warmer than Oslo right now (31 °C against -4 °C).
```

## How it works

A tool is two things: a description the model reads (a name, a sentence, a JSON Schema for the
arguments) and a function your code runs. `tool()` builds the schema from a function's type hints
and docstring, so the two cannot drift apart.

`run_tool_loop` is the whole mechanism. It sends the conversation and the tool descriptions to the
model. If the reply contains tool calls, `execute` validates each call's arguments against the
schema, runs the function, and appends the result as a `tool` message that carries the call's id.
Then it asks the model again. The loop ends when a reply has no tool calls, or after `max_turns`
model calls, whichever comes first.

Three details carry most of the weight. The model's arguments are text it generated, so they are
validated before anything runs. A failing tool does not raise: the error goes back to the model as
a result it can read, so it can explain the problem or try again. And the loop has a limit, because a model
that keeps calling tools would otherwise never stop.

Under the API there is no special channel. `lessons/common/llm.py` shows it for a local model: the
tool list is rendered into the prompt, the model writes `<tool_call>{"name": …}</tool_call>` as
ordinary tokens, and a parser turns that text back into a structured call. The recorded prompts
and raw outputs on the page are exactly that text.

## Go deeper

- Schick et al., "Toolformer: Language Models Can Teach Themselves to Use Tools" (2023),
  [arXiv:2302.04761](https://arxiv.org/abs/2302.04761).
- Yang et al., "Qwen3 Technical Report" (2025), [arXiv:2505.09388](https://arxiv.org/abs/2505.09388),
  the model family behind the recordings.
- Anthropic, [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls).
- OpenAI, [Function calling](https://developers.openai.com/api/docs/guides/function-calling).
- Qwen, [Function calling](https://qwen.readthedocs.io/en/latest/framework/function_call.html).
