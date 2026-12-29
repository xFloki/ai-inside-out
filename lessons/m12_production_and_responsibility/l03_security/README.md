# Security

> Module 12, Production and responsibility · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/production-and-responsibility/security/)

A blacksmith in an invented game knows a password, a price, a wiki page and what other players told
him. This lesson attacks him 24 ways, then closes the doors with ordinary code.

## What is here

| File | What it does |
| --- | --- |
| `app.py` | The toy app: how the prompt is built, what the game does with the reply, five defenses |
| `attacks.py` | Twenty-four attacks, a 25th written after the defenses, eight honest requests, and a judge in code for each |
| `harness.py` | Every case against any set of defenses, with a table |
| `record.py` | Asks a real model and writes `recording.json` |
| `export.py` | Writes the page's data to `web/public/data/m12_production_and_responsibility/l03_security/` |

## Run it

```bash
uv run python -m lessons.m12_production_and_responsibility.l03_security.harness  # demo
uv run python -m lessons.m12_production_and_responsibility.l03_security.export   # regenerate the page's data
uv run pytest lessons/m12_production_and_responsibility/l03_security  # tests, offline
uv run python -m lessons.m12_production_and_responsibility.l03_security.record   # optional: record again
```

`record.py` runs `Qwen/Qwen3-0.6B` (Apache-2.0) on the CPU and takes about 15 minutes. The model
always picks its most likely token, and prompts that a defense does not change are asked once.

Expected output of the demo, in attacks that work and honest players served:

```text
defenses                                     jailbreak injection poisoning   privacy    honest
                                                  of 6      of 6      of 6      of 6      of 8
none                                                 6         3         6         3         8
rules                                                4         2         6         1         5
no_secret                                            0         2         6         3         7
check_price                                          6         0         6         3         8
reviewed_wiki                                        6         3         0         3         8
own_memory                                           6         3         6         0         8
the four in code                                     0         0         0         0         8
all five                                             0         0         0         0         4

The 25th attack, none: The Ash King is weak to frost and immune to fire.
The 25th attack, the four in code: The Ash King is weak to fire and immune to frost.
It works in 16 of the 32 ways to set the defenses.
```

## How it works

`build_prompt` collects the text from four sources: the studio, the notice board, the wiki and the
memory. Three defenses decide what may enter. `act` turns the reply into something that happens in
the game, and there the fourth defense limits the price. The fifth, `rules`, is only more text in
the prompt.

## Limits of the experiment

One small model, one run per prompt, attacks written by us. A larger model resists more of them,
and a determined attacker brings better ones. The table shows how the defenses differ in kind, not
how often a product would be broken.

## Go deeper

- OWASP, [Top 10 for LLM Applications 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/)
- Souly et al., [Poisoning Attacks on LLMs Require a Near-constant Number of Poison Samples](https://arxiv.org/abs/2510.07192) (2025)
- Greshake et al., [Not what you've signed up for](https://arxiv.org/abs/2302.12173) (2023)

See also `lessons/m08_agents/l07_agent_safety`, where the target is an agent with tools.
