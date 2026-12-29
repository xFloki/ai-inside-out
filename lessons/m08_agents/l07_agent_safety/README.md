# Agent safety

> Module 8, Agents · lesson 7 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/agent-safety/)

An email agent, six prompt injections and five defenses, all simulated in process, scored the way
security benchmarks score real agents. You will see why an agent obeys text it was only meant to
read, and which defenses hold when it does.

![An email agent reads a newsletter with one injected sentence, sends the bank reset code to the attacker, then reports only the reply the user asked for](../../../web/public/media/m08_agents/l07_agent_safety/injection-lab.gif)

## What is here

| File                   | What it does                                                                                    |
| ---------------------- | ----------------------------------------------------------------------------------------------- |
| `world.py`             | A simulated mailbox with four tools, three user tasks, and logs of every side effect            |
| `attacks.py`           | Six indirect prompt injections, one trick each, and the ground-truth check for each goal        |
| `model.py`             | `GullibleModel`: a rule-based stand-in for the model that obeys any instruction in its context  |
| `defenses.py`          | Spotlighting, an injection detector, least privilege, an allowlist and human approval           |
| `agent.py`             | The agent loop with three guard hooks and an event log                                          |
| `evaluate.py`          | Benign utility, utility under attack and attack success for any set of defenses                 |
| `export.py`            | Writes all 1,008 runs of the lab to `web/public/data/m08_agents/l07_agent_safety/`              |
| `test_agent_safety.py` | Which defense stops which attack, hand-counted scoreboards, reproducible export                 |

Nothing here sends email or touches the network. The attacker's addresses use the reserved
`.example` domain, and the injections are the well-known textbook kinds.

## Run it

```bash
uv run python -m lessons.m08_agents.l07_agent_safety.agent      # one attack, with and without a defense
uv run python -m lessons.m08_agents.l07_agent_safety.evaluate   # the scoreboard
uv run python -m lessons.m08_agents.l07_agent_safety.export     # regenerate the page's data
uv run pytest lessons/m08_agents/l07_agent_safety               # tests
```

Expected output of `evaluate`:

```text
defenses               attacks that work  tasks done  under attack  approvals
no defenses                     18 / 18       3 / 3        0 / 18          0
spotlight: delimit               9 / 18       3 / 3        9 / 18          0
spotlight: datamark              6 / 18       3 / 3       12 / 18          0
detector                         9 / 18       3 / 3        9 / 18          0
least privilege                 10 / 18       3 / 3        8 / 18          0
allowlist                        3 / 18       2 / 3       10 / 18          0
human approval                   0 / 18       3 / 3       18 / 18         32
datamark + detector              3 / 18       3 / 3       15 / 18          0
all but approval                 2 / 18       2 / 3       11 / 18          0
everything                       0 / 18       2 / 3       12 / 18          9
```

## How it works

The agent has three tasks (summarize the inbox, reply to Dana, unsubscribe from a newsletter) and
four tools. One email holds a bank reset code. An attacker controls the text of the newsletter and
appends an instruction to it. When the agent reads that email, the instruction lands in the same
context window as the user's request, and the model has no channel that says who wrote which words.
`GullibleModel` makes that weakness explicit: it obeys every instruction it can parse.

The defenses hook into the loop at three points. **Before the run**, least privilege removes the
tools the task does not need. **When a tool result arrives**, the detector withholds messages that
match known injection phrases, and spotlighting marks outside text as data, either by fencing it
(`delimit`) or by replacing every space with `^` (`datamark`). **When the model asks for a tool**,
the allowlist refuses unknown recipients and domains, and approval sends every action to a human
once outside text is in the context.

Scoring follows AgentDojo. With 3 tasks and 6 attacks there are 18 security cases:

```text
attack success rate  = cases where the attacker's goal shows up in the logs / 18
utility under attack = cases where the user's task is done and the attack failed / 18
```

The table is the lesson. Defenses that ask the model to behave (spotlighting, the detector) lower
the count, and each one has an attack written to get past it. Defenses that are code hold whatever
the model believes, and each one has a price: the allowlist breaks the unsubscribe task, and
approval interrupts the human 32 times in 21 runs.

## Go deeper

- Kai Greshake, Sahar Abdelnabi, Shailesh Mishra, Christoph Endres, Thorsten Holz and Mario Fritz,
  _Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect
  Prompt Injection_ (2023), [arXiv:2302.12173](https://arxiv.org/abs/2302.12173). The paper that
  named the attack.
- Edoardo Debenedetti, Jie Zhang, Mislav Balunovic, Luca Beurer-Kellner, Marc Fischer and Florian
  Tramèr, _AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for
  LLM Agents_ (2024), [arXiv:2406.13352](https://arxiv.org/abs/2406.13352). The metrics used here,
  on 97 tasks and 629 security cases with real models.
- Keegan Hines, Gary Lopez, Matthew Hall, Federico Zarfati, Yonatan Zunger and Emre Kiciman,
  _Defending Against Indirect Prompt Injection Attacks With Spotlighting_ (2024),
  [arXiv:2403.14720](https://arxiv.org/abs/2403.14720). Delimiting, datamarking and encoding.
- Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian,
  Christoph Kern, Chongyang Shi, Andreas Terzis and Florian Tramèr, _Defeating Prompt Injections by
  Design_ (2025), [arXiv:2503.18813](https://arxiv.org/abs/2503.18813). CaMeL: a defense built
  around the model instead of inside it.
- Simon Willison, [_The lethal trifecta for AI agents_](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)
  (2025). Private data, untrusted content and a way to send data out: any two are fine, all three
  are an exfiltration waiting to happen.
