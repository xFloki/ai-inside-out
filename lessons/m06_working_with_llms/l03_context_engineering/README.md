# Context engineering

A language model has no memory between calls: it knows what is in the prompt of the current call
and nothing else. This lesson replays one support conversation (12 rounds, 19 model calls) through
a window of 2,048 tokens under four strategies: keep everything, drop the oldest rounds, clear old
tool results, or replace old rounds with a summary. For every call it records what was in the
prompt, which facts had already left it, and what the call cost with and without a prompt cache.

![The context window fills block by block until a call no longer fits and is rejected](../../../web/public/media/m06_working_with_llms/l03_context_engineering/context-window.gif)

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/working-with-llms/context-engineering/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m06_working_with_llms.l03_context_engineering.demo     # the four strategies compared
uv run python -m lessons.m06_working_with_llms.l03_context_engineering.export   # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l03_context_engineering             # the tests
```

Each command takes a few seconds and downloads nothing. Token counts and summaries were recorded
once with Qwen3-1.7B (Apache-2.0) and are committed in `recorded/`. To record them again, run
`record`: it downloads the model (about 4 GB) and takes a few minutes on a CPU.

```bash
uv run python -m lessons.m06_working_with_llms.l03_context_engineering.record
```

## Expected output

The demo prints exactly this (a test compares this block with the real output):

```text
A window of 2,048 tokens, 256 of them reserved for the answer.
Tokens counted with the Qwen3 tokenizer, summaries written by Qwen3-1.7B.
Dollars at Claude Sonnet 5.6 list prices, read on 2026-12-29.

strategy              accepted  prompt tokens  largest  no cache   cached  from cache
everything, no limit     19/19         41,584    3,225    0.0895   0.0182        92%
keep_everything           6/19          7,461    1,567    0.0166   0.0062        79%
sliding_window           19/19         28,385    1,791    0.0631   0.0244        78%
clear_tool_results       19/19         28,630    1,790    0.0635   0.0240        78%
compact                  19/19         24,629    1,682    0.0615   0.0235        85%

sliding_window      before call  7: dropped 1 round(s)
sliding_window      before call 11: dropped 1 round(s)
sliding_window      before call 15: dropped 1 round(s)
sliding_window      call 15 needs a fact that is gone: new delivery day, neighbor as fallback
sliding_window      before call 16: dropped 1 round(s)
clear_tool_results  before call  7: cleared 1 tool result(s)
clear_tool_results  before call 10: cleared 1 tool result(s)
clear_tool_results  before call 13: cleared 1 tool result(s)
clear_tool_results  before call 17: cleared 1 tool result(s)
clear_tool_results  before call 19: cleared 1 tool result(s)
compact             before call  7: compacted 926 tokens into 87
compact             before call 13: compacted 967 tokens into 103
compact             call 15 needs a fact that is gone: neighbor as fallback
```

## Files

| File                          | What it is                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------- |
| `context.py`                  | Blocks, the four strategies and the replay. Start here.                         |
| `cost.py`                     | The cache rule (shared prefix) and what each call costs at three price lists.   |
| `conversation.py`             | The conversation, the system prompt, the tools and the five facts it tracks. |
| `with_libraries.py`           | Token counting, caching and server-side context editing with the Claude API.    |
| `demo.py`                     | Prints the table above.                                                         |
| `record.py`, `recorded.py`    | Record token counts and summaries with a real model, and read them back.        |
| `export.py`                   | Writes `replay.json`, the data the interactive page shows.                      |
| `test_context_engineering.py` | The strategies on tiny inputs, the cache rule by hand, and the recorded run.    |

## What to notice

- **Something is always lost, and it differs.** The sliding window has dropped the delivery day by
  the time the customer asks for it at call 15. The summary kept the day and lost the neighbor who
  would take the parcel. Clearing tool results kept both, because the dialogue had already
  repeated what mattered from them.
- **A summary is an extra call.** The two compactions read 2,041 tokens and are billed, but the
  "prompt tokens" column counts only the 19 calls of the conversation.
- **Trimming breaks the cache.** Without a cache every strategy is cheaper than sending everything.
  With one, sending everything in a larger window is the cheapest, because each prompt then starts
  with the whole previous prompt. An edit near the start makes everything after it new again. Compaction is the exception: its 19 calls cost slightly less than sending everything (1.75 against 1.82 cents at the Sonnet 5.6 prices), and the two summary calls add 0.60.
- **Summaries make mistakes.** The first recorded summary says the order was delivered on
  December 5. It was a failed attempt. After compaction, that sentence is all the model knows about those rounds.

Simplifications: only five facts are tracked, and other details are lost too (the order number, the name of the lamp), the replies were written for the lesson and are the same under every strategy,
the cache works on whole blocks, and it has no minimum length or expiry. Prices are Anthropic's
list prices, read on 2026-12-29.

## Go deeper

- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic (2025).
- [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172), Liu et al. (2023).
- [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), Claude API documentation.
