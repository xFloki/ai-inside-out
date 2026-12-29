# Module 12: Production and responsibility

What changes when a model leaves the notebook and strangers start using it. Each lesson has
runnable code here and an interactive page on the site.

| Lesson | What you build | Page |
| --- | --- | --- |
| [l01_serving](l01_serving/) | A batching simulator driven by timings of a real model, and a cost calculator | [Serving](https://xfloki.github.io/ai-inside-out/production-and-responsibility/serving/) |
| [l02_observability_and_guardrails](l02_observability_and_guardrails/) | A tracer, an input guard, an output guard, and an error rate measured on 40 real answers | [Observability and guardrails](https://xfloki.github.io/ai-inside-out/production-and-responsibility/observability-and-guardrails/) |
| [l03_security](l03_security/) | A red-team harness: 24 attacks through four doors, and defenses in code | [Security](https://xfloki.github.io/ai-inside-out/production-and-responsibility/security/) |
| [l04_limits_and_safety](l04_limits_and_safety/) | A bias found in real word vectors, removed, and found again | [Limits and safety](https://xfloki.github.io/ai-inside-out/production-and-responsibility/limits-and-safety/) |

The first three lessons share an invented game, Ember Hollow, and its blacksmith. The model
behind it is real and small (Qwen3-0.6B, Apache-2.0), so its mistakes are frequent enough to
study. Its answers were recorded once and are kept in each lesson's `recording.json`: the demos,
the tests and the pages read those files, and none of them needs to run the model.

The lessons repeat one idea from four sides: a system that looks fine has to be measured by
something other than itself. A machine can be busy and still slow, an answer fluent and still
wrong, a rule written down and still ignored, a score perfect and the problem still there.

```bash
uv run pytest lessons/m12_production_and_responsibility      # every test of the module, offline
```
