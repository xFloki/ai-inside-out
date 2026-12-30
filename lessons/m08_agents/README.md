# Module 8: Agents

Models that act: loops, tools, memory and safety. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_agent_loop](l01_agent_loop/) | An agent is a model, tools and a loop. | [The agent loop](https://xfloki.github.io/ai-inside-out/agents/agent-loop/) |
| [l02_mcp](l02_mcp/) | The Model Context Protocol: servers, clients, tools and resources. | [Model Context Protocol](https://xfloki.github.io/ai-inside-out/agents/mcp/) |
| [l03_memory](l03_memory/) | Short and long-term memory, memory files and compaction. | [Memory](https://xfloki.github.io/ai-inside-out/agents/memory/) |
| [l04_patterns](l04_patterns/) | Workflows versus agents: chaining, routing, parallelization, orchestrator-workers and evaluator-optimizer. | [Agent patterns](https://xfloki.github.io/ai-inside-out/agents/patterns/) |
| [l05_multi_agent](l05_multi_agent/) | Subagents, orchestration and agent-to-agent protocols; when they help and when they hurt. | [Multi-agent systems](https://xfloki.github.io/ai-inside-out/agents/multi-agent/) |
| [l06_coding_and_computer_use](l06_coding_and_computer_use/) | Coding agents, computer use and skills. | [Coding agents and computer use](https://xfloki.github.io/ai-inside-out/agents/coding-and-computer-use/) |
| [l07_agent_safety](l07_agent_safety/) | Prompt injection, sandboxing, permissions, human approval and evaluating agents. | [Agent safety](https://xfloki.github.io/ai-inside-out/agents/agent-safety/) |
| [l08_agent_graphs](l08_agent_graphs/) | Agents as graphs: nodes, edges, shared state, branches, cycles and checkpoints. | [Agent graphs](https://xfloki.github.io/ai-inside-out/agents/agent-graphs/) |
| [l09_harness_and_loops](l09_harness_and_loops/) | The harness around the model: instructions, tools, permissions, checks and feedback loops, and the evals that say whether the agent got better. | [Harnesses and loops](https://xfloki.github.io/ai-inside-out/agents/harness-and-loops/) |
| [l10_many_tools_and_remote_servers](l10_many_tools_and_remote_servers/) (optional) | What a hundred tools cost, how to search for the right one, and how a remote server knows who is asking. | [Many tools and remote servers](https://xfloki.github.io/ai-inside-out/agents/many-tools-and-remote-servers/) |

An agent is a model, tools and a loop. The first lessons build that loop and the parts around it. The
middle ones ask when more structure, or more agents, helps. The last ones cover what keeps an agent
safe, how to draw it as a graph, and the harness that says whether it got better.

```bash
uv run pytest lessons/m08_agents      # every test of the module, offline
```
