# Many tools and remote servers

> Module 8, AI agents · lesson 10, optional · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/many-tools-and-remote-servers/)

Two questions that come up once an agent is connected to many MCP servers. What happens when it has a
hundred tools: does it still pick the right one, and what does that cost? And how does a server that is
not on your computer know who is asking?

## What is here

| File | What it does |
|---|---|
| `catalog.py` | 100 tools of an invented theme park, on ten servers, and 40 requests with the tool each one needs |
| `search.py` | A small search over the tools, and the loop that lets the model use it |
| `evaluate.py` | The 40 requests with 10, 50 and 100 tools in the prompt, and with two searches |
| `record.py` | Asks a local model and saves its replies in `recorded/replies.json` |
| `remote.py` | A remote MCP server that checks a token: signature, expiry, audience, scope |
| `export.py` | Writes the page's data to `web/public/data/m08_agents/l10_many_tools_and_remote_servers/` |
| `test_many_tools.py` | The search, the loop, every way to be refused, and the same answers over a real port |

## Run it

```bash
uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.evaluate   # the tools
uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.remote     # the server
uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.export     # regenerate the page's data
uv run pytest lessons/m08_agents/l10_many_tools_and_remote_servers               # tests
```

Expected output of `evaluate`. The three numbers in brackets are requests that use the tool's own words
(12), that have a neighbor that sounds as good (16), and that use other words (12):

```text
           10  right 40 of 40 [12, 16, 12]  tokens read 615
           50  right 39 of 40 [12, 16, 11]  tokens read 2,850
          100  right 40 of 40 [12, 16, 12]  tokens read 5,678
       search  right 30 of 40 [11, 11, 8]  tokens read 617
better search  right 36 of 40 [12, 15, 9]  tokens read 834
```

## How it works

`with_all` puts a list of tools in the prompt and keeps the tool that the model calls. `with_search` shows
only `search_tools`. When the model calls it, `search` returns the tools that share the rarest words with the
query, and these join the prompt of the next call. The better search returns ten tools in place of five and
tells the model to search for an action and a thing.

The score of a tool adds up the words it shares with the query, and a rare word counts for more:

$$\text{score}(q, t) = \sum_{w \in q \cap t} \log \frac{100}{n_w}$$

Here $n_w$ is how many of the 100 tools contain the word $w$.

`answer` is the server as a function: headers and a message in, a status and a reply out. `check_token`
refuses with 401 a token that is forged, expired or made for another server, and with 403 a real one that
lacks the permission. `serve` puts it behind a port on this computer.

**Where the numbers come from.** Gemma 4 E4B (4-bit, llama.cpp) on a CPU, always taking the most likely token.
The tokens are the ones that the server counted, added up over all calls for a request. Two requests were
reworded after a first run, because the model asked back for a date that they did not give. The tools were
written for this lesson and are short and different from each other, which makes the choice easier.

**What the server leaves out.** The login itself, HTTPS, streams, and the discovery of the login service. The
token uses one shared secret, so this server could write its own. Use a library for real ones.

## Go deeper

- [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), in the MCP specification.
- [Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool), Claude documentation.
- Tiantian Gan and Qiyao Sun, [RAG-MCP](https://arxiv.org/abs/2505.03275) (2025).
