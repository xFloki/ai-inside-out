# Memory

> Module 8, Agents · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/memory/)

A model remembers nothing between calls. What an agent "remembers" is whatever your code decides to
send again: this lesson builds the policies that decide, and a memory file that outlives the
conversation.

## What is here

| File              | What it does                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------- |
| `memory.py`       | Four context policies, the session that applies them before every model call, and a memory file |
| `task.py`         | The long task: seven user messages and the six files they make the assistant read               |
| `record.py`       | Runs the task with Qwen3-1.7B under each policy, with a 1,024-token window, and two visits      |
| `recordings.json` | The result of `record.py`, committed so nothing here needs a model to run                       |
| `export.py`       | Checks the recording against the code and writes `web/public/data/m08_agents/l03_memory/`       |
| `test_memory.py`  | Tests: each policy on a conversation you can count by hand, the session, the memory file         |

## Run it

```bash
uv run python -m lessons.m08_agents.l03_memory.memory     # demo, scripted model
uv run python -m lessons.m08_agents.l03_memory.export     # regenerate the page's data
uv run pytest lessons/m08_agents/l03_memory               # tests
```

Expected output of the demo (three turns of the task in a window of 290 estimated tokens):

```text
window: 290 estimated tokens

keep_everything      failed on call 5: 297 tokens do not fit in 290
sliding_window       last call sent 253 tokens, kept 8 of 12 messages intact, first user message kept: no
clear_tool_results   last call sent 264 tokens, kept 10 of 12 messages intact, first user message kept: yes
```

## How it works

A `Session` keeps two lists. `transcript` is everything that was said and only grows. `context`
is what the next model call will be sent. Before every call the session passes the context through
a policy, and the policy's answer becomes the new context. That one line is all of short-term
memory.

The four policies differ in what they give up when the context is larger than the limit (the
window minus the room reserved for the reply):

- `keep_everything` gives up nothing, so the call fails with a context overflow.
- `sliding_window` drops the oldest turns. A turn is a user message and everything up to the next
  one, so a tool result never loses the call that asked for it.
- `clear_tool_results` replaces the oldest tool results with a one-line placeholder. Questions and
  answers stay, and the agent can call the tool again.
- `compact` asks the model to summarize everything except the turn in progress, and puts the
  summary in its place. It costs an extra model call, and what the summary omits is gone.

Sizes are measured in tokens with the model's own tokenizer (`LocalLLM.count_tokens`), because a
window is a number of tokens, not of messages or characters.

Long-term memory is a different mechanism with the same idea. `MemoryFile` is a Markdown file. The
model saves a note by calling a `remember` tool, and `system_prompt` puts the file's contents at
the top of the next session. Nothing carries over between sessions except that file.

## Go deeper

- Packer et al., "MemGPT: Towards LLMs as Operating Systems" (2023),
  [arXiv:2310.08560](https://arxiv.org/abs/2310.08560).
- Liu et al., "Lost in the Middle: How Language Models Use Long Contexts" (2023),
  [arXiv:2307.03172](https://arxiv.org/abs/2307.03172).
- Anthropic, "Effective context engineering for AI agents" (2025),
  [anthropic.com/engineering](https://anthropic.com/engineering/effective-context-engineering-for-ai-agents).
- Anthropic, "Context editing",
  [API documentation](https://platform.claude.com/docs/en/build-with-claude/context-editing).
