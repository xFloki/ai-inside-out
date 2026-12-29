# The Model Context Protocol

> Module 8, Agents · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/mcp/)

The Model Context Protocol (MCP) is how an application offers tools and data to any model-powered
program. This lesson writes a server and a client from scratch, in the protocol revision of
2026-07-28, and checks both against the official SDK.

![A question crosses four lifelines: you, the model, the host and the MCP server. The host exchanges JSON-RPC messages with the server and plain chat messages with the model, and the JSON of each message is printed beside the diagram.](../../../web/public/media/m08_agents/l02_mcp/mcp-sequence.gif)

## What is here

| File              | What it does                                                                                         |
| ----------------- | ---------------------------------------------------------------------------------------------------- |
| `shop.py`         | The thing being offered: a bike shop's prices, orders and notes. Knows nothing about MCP             |
| `server.py`       | An MCP server from scratch: JSON-RPC over stdin and stdout, two tools, four resources                |
| `client.py`       | An MCP client from scratch: starts a server as a child process and keeps a log of every message      |
| `host.py`         | The application around them: gives the server's tools to a model and routes its tool calls           |
| `sdk_server.py`   | The same server written with the official Python SDK, in a quarter of the lines                      |
| `record.py`       | Runs four questions through Qwen3-1.7B, the host, the client and the server, and saves every message |
| `recordings.json` | The result of `record.py`, committed so nothing here needs a model to run                            |
| `export.py`       | Replays the recording against the server and writes `web/public/data/m08_agents/l02_mcp/`            |
| `test_mcp.py`     | Tests: every method and error, two processes over a pipe, and both directions against the SDK        |

## Run it

```bash
uv run python -m lessons.m08_agents.l02_mcp.client     # demo: our client talks to our server
uv run python -m lessons.m08_agents.l02_mcp.host       # a (scripted) model uses the server
uv run python -m lessons.m08_agents.l02_mcp.export     # regenerate the page's data
uv run pytest lessons/m08_agents/l02_mcp               # tests
```

Expected output of the first demo:

```text
server: corner-bike-shop 1.0.0, MCP 2026-07-28
capabilities: ['resources', 'tools']

tool      get_price        Look up the current price of one product, in euros.
tool      monthly_revenue  Add up the value of every order in one month (march or april), in euros.
resource  shop://notes.md              text/markdown
resource  shop://orders/april.csv      text/csv
resource  shop://orders/march.csv      text/csv
resource  shop://prices.json           application/json

tools/call monthly_revenue(march) → {"month": "march", "orders": 4, "revenue_eur": 200}
tools/call get_price(unicycle)    → isError=True: Unknown product 'unicycle'. Products: helmet, bell, lock, pump.
resources/read shop://notes.md    → '- Pumps were out of stock all of March.\n- From May, helmets go up to 49 euros.\n- Ask Jo about the missing invoice for the April locks.'

12 JSON-RPC messages crossed the pipe.
```

To point a real MCP application at the server, give it this command (run from the repository
root): `uv run python -m lessons.m08_agents.l02_mcp.server`.

## How it works

MCP is JSON-RPC 2.0: a request is a JSON object with an `id`, a `method` and `params`, and the
response repeats the `id` with either a `result` or an `error`. Over the stdio transport each
message is one line of text. The client starts the server as a child process, writes requests to
its standard input and reads responses from its standard output. Closing the input shuts the
server down.

`server.py` is a table from method names to functions. `server/discover` says which protocol
versions and features the server has. `tools/list` returns each tool's name, description and JSON
Schema, which is exactly what a model needs to call it. `tools/call` runs one. `resources/list` and
`resources/read` expose read-only data by URI. Since revision 2026-07-28 the protocol is stateless:
there is no opening handshake, and every request carries the protocol version and the client's
capabilities in `params._meta`, which `handle` checks before doing anything else.

Failures come in two kinds, and keeping them apart is the point of the design. A tool that runs and
fails returns a normal result with `isError: true`, so the model can read the message and try
something else. A request that is wrong (unknown tool, unknown resource, missing metadata) gets a
JSON-RPC error, which is for the program, not the model.

The model never speaks MCP. `host.py` lists the server's tools, hands them to the model as ordinary
tool descriptions, and turns each tool call the model writes into a `tools/call` request.

## Go deeper

- [Model Context Protocol specification, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28).
- [JSON-RPC 2.0 specification](https://www.jsonrpc.org/specification) (2010, revised 2013).
- [The official Python SDK](https://github.com/modelcontextprotocol/python-sdk), which `sdk_server.py` uses.
