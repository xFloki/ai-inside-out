# Multi-agent systems

> Module 8, Agents · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/multi-agent/)

A lead agent that delegates to subagents, measured against a single agent on two tasks: one where
the pieces are independent and one where they must agree. You will see what a subagent is (a fresh
context window behind a tool), what it buys, what it costs, and what it was never told.

## What is here

| File                  | What it does                                                                               |
| --------------------- | ------------------------------------------------------------------------------------------ |
| `agents.py`           | The agent loop, the `delegate` tool that starts a subagent, a trace with a simulated clock |
| `tasks.py`            | The two tasks, the scripted model, the six runs and the demo                               |
| `a2a.py`              | An Agent Card and one `SendMessage` round trip in the shape of the A2A protocol            |
| `with_agent_sdk.py` | The same helper as a subagent of the Claude Agent SDK (needs a key, not run by the tests) |
| `export.py`           | Writes the runs and the A2A exchange to `web/public/data/m08_agents/l05_multi_agent/`      |
| `test_multi_agent.py` | Fresh contexts, the clock, token accounting, the trade-offs, the real check of the code    |

## Run it

```bash
uv run python -m lessons.m08_agents.l05_multi_agent.tasks    # demo: six runs compared
uv run python -m lessons.m08_agents.l05_multi_agent.a2a      # the A2A request and response
uv run python -m lessons.m08_agents.l05_multi_agent.export   # regenerate the page's data
uv run pytest lessons/m08_agents/l05_multi_agent             # tests
```

Expected output of the demo:

```text
task     mode                                   calls  tokens lead ctx  seconds  outcome
broad    1 agent, one call per turn                10    5555     1073     18.7  ok: Recommendation: Brisk-Embed.
broad    1 agent, parallel tool calls               2    1166     1005      5.5  ok: Recommendation: Brisk-Embed.
broad    lead + 3 subagents                         8    2232      416     10.1  ok: Recommendation: Brisk-Embed.
coupled  1 agent                                    1     104      104      1.5  ok: total = 50.0
coupled  lead + 2 subagents                         4     644      284      5.5  FAIL: KeyError: 'value'
coupled  lead + 2 subagents, context passed on      5     989      352      8.1  ok: total = 50.0

tokens = input + output over every model call. seconds are simulated.
```

The model is scripted and the three embedding models are made up. The loop, the delegation and
the final check are real, and tokens are estimated at 4 characters each: the coupled task executes the code the agents wrote.

## How it works

`delegate` is a tool whose implementation is `run_agent`. Calling it starts a second run of the
same loop with a new list of messages: a system prompt and the brief. The subagent never sees the
lead's conversation, and only its last message goes back to the lead as the tool result.

That one design decision explains every number in the table. Cost is counted as

```text
total tokens = Σ over model calls (input tokens + output tokens)
```

and every call sends its whole context again. On the broad task the three subagents read the nine
pages and return one line each, so the lead's context peaks at 416 tokens instead of about 1,000.
Each subagent pays for its own system prompt and brief, and makes two model calls of its own,
so the run costs 2,232 tokens against 1,166 for one agent that asks for all nine pages in one turn,
and it is slower. It is still cheaper than one agent that reads a page per turn (5,555 tokens),
because that agent re-sends an ever longer context ten times.

On the coupled task, isolation is the problem. The parser subagent names its field `amount`. The
other subagent was never told, guesses `value`, and the combined program raises `KeyError`. One
agent does not have this problem, and neither do two subagents when the lead passes the first
one's code along, at the price of more tokens and of running them one after the other.

`a2a.py` shows the same idea across organizations: a remote agent described by an Agent Card,
reached with a `SendMessage` request, answering with a task and its artifacts.

## Go deeper

- Anthropic, [_How we built our multi-agent research system_](https://www.anthropic.com/engineering/multi-agent-research-system)
  (2025). A production lead-and-subagents system, with its costs: about 15 times the
  tokens of a chat, and what a good brief contains.
- Walden Yan, [_Don't Build Multi-Agents_](https://cognition.com/blog/dont-build-multi-agents)
  (Cognition, 2025). The case against: share context, because actions carry implicit decisions.
- [Agent2Agent (A2A) Protocol specification](https://a2a-protocol.org/latest/specification/). The
  wire format that `a2a.py` sketches. As of December 2026 the released version is 1.0 and the
  project is hosted by the Linux Foundation.
