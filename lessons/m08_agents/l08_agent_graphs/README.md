# Agents as graphs

> Module 8, Agents · lesson 8 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/agent-graphs/)

An agent written as a graph: nodes that do the work, edges that choose what runs next, and one
shared state that is saved after every step. You will build the engine in about 60 lines and see
it branch, run two nodes in one step, loop, wait for a person, crash and continue.

![The refund graph stops before the approval node, a person says yes, and the run goes on to the refund and the reply](../../../web/public/media/m08_agents/l08_agent_graphs/graph-runner.gif)

## What is here

| File                   | What it does                                                                              |
| ---------------------- | ----------------------------------------------------------------------------------------- |
| `graph.py`             | The engine: state, nodes, edges, reducers, checkpoints, pausing, editing a checkpoint     |
| `refunds.py`           | A refund agent as a graph, with a scripted model and a pretend payment service            |
| `with_langgraph.py`    | The pause and the resume in LangGraph (optional, not a dependency of the course)          |
| `export.py`            | Records eight runs to `web/public/data/m08_agents/l08_agent_graphs/`                      |
| `test_agent_graphs.py` | Parallel steps, reducers, loop limits, pausing, going back, and paying once after a crash |

## Run it

```bash
uv run python -m lessons.m08_agents.l08_agent_graphs.refunds   # demo: four tickets and a crash
uv run python -m lessons.m08_agents.l08_agent_graphs.export    # regenerate the page's data
uv run pytest lessons/m08_agents/l08_agent_graphs              # tests
uv run --with langgraph python -m lessons.m08_agents.l08_agent_graphs.with_langgraph
```

Expected output of the demo:

```text
lamp, 30 euros
  read > lookup > policy+history > decide > refund > write > check > write > check
  3 model calls, paid [('A17', 30)]
  I am sorry about the desk lamp. I have refunded 30 euros to your card.

chair, 180 euros, person says yes
  read > lookup > policy+history > decide > approve > refund > write > check > write > check
  3 model calls, paid [('B42', 180)]
  I am sorry about the office chair. I have refunded 180 euros to your card.

chair, 180 euros, person says no
  read > lookup > policy+history > decide > approve > write > check
  2 model calls, paid []
  I am sorry about the office chair. I cannot refund the 180 euros, but I can offer a repair.

no order number
  read > lookup > ask
  2 model calls, paid []
  Sorry about that. Could you send me the order number? It is in your receipt.

payment service pays, then the connection drops
  start again, with key  4 model calls, refunds paid: 1
  resume, with key       3 model calls, refunds paid: 1
  resume, no key         3 model calls, refunds paid: 2
```

The model is scripted, so the output is the same every time. The engine, the pause, the crash and
the double payment are real behavior of the code.

## How it works

One step of the engine has four parts: run every node that is due on the same copy of the state,
merge what they return, ask the edges who is due next, and save a checkpoint. A run ends when
nobody is.

- **Merging.** A node returns only the keys it changes. Two nodes that write the same key in the
  same step are an error, unless the key has a reducer that says how to combine the values.
- **Pausing.** Before a node in `pause_before` the engine returns. The last checkpoint holds the
  state and the nodes that are due, which is all it takes to continue later.
- **Crashing.** A step that raises saves nothing, so the history still ends at the step before it.
  Resuming runs the failed node again from its beginning. If that node already did something in the
  world, it does it twice, unless the other side can recognize the request. That is the job of the
  idempotency key in `Payments.refund`.

## Go deeper

- LangChain, [_Graph API overview_](https://docs.langchain.com/oss/python/langgraph/graph-api). State,
  nodes, edges, reducers and steps in a widely used library of this kind.
- LangChain, [_Durable execution_](https://docs.langchain.com/oss/python/langgraph/durable-execution).
  Checkpoints, and why side effects must be safe to repeat.
- Malewicz et al., [_Pregel: A System for Large-Scale Graph Processing_](https://doi.org/10.1145/1807167.1807184)
  (2010). Where the idea of synchronized steps over a graph comes from.
