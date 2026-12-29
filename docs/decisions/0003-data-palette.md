# 0003. One color per kind of thing, tokens only

Status: accepted · Date: 2026-12-29 · Decided by: planning thread, FW

## Context

Sixty-nine lessons with dozens of visualizations. If each picks its own colors, the learner
relearns the legend on every page and the site looks like a collage.

## Decision

Seven data colors, each meaning one kind of thing in every piece, figure and inline highlight:

| Token           | Meaning                                  |
| --------------- | ---------------------------------------- |
| `--c-token`     | text, tokens, raw input                  |
| `--c-vector`    | embeddings, activations, hidden states   |
| `--c-attention` | attention, connections, retrieval links  |
| `--c-param`     | weights, parameters                      |
| `--c-grad`      | loss, error, gradients                   |
| `--c-prob`      | probabilities, outputs, predictions      |
| `--c-tool`      | tools, external systems, agents' actions |

Chrome is monochrome; hue always means data. Lesson components may use only design tokens, never
raw color values. Values and their validation (contrast, color-blind separation, both themes)
are in `docs/DESIGN.md` and `web/src/styles/tokens.css`.

## Consequences

After two lessons the learner reads the colors without a legend. The lesson doctor rejects raw
colors and unknown tokens in lesson code (`raw-color`, `unknown-token`), with an explicit,
reviewed escape (`doctor-allow raw-color: reason`). A piece that needs an eighth category has to
reuse a meaning or stay monochrome.

## Revisit when

A whole module needs a category that none of the seven covers.
