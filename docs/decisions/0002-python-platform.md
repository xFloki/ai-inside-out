# 0002. One uv project, NumPy first, offline tests

Status: accepted · Date: 2026-12-29 · Decided by: planning thread, FH

## Context

Every lesson has runnable code. Learners should install once and run anything; agents and CI
should get the same environment; tests must not depend on the network or on API keys.

## Decision

- One root `pyproject.toml` managed with **uv**; the package is `lessons`, installed editable.
  Lessons are run as modules (`uv run python -m lessons.<module>.<lesson>.<file>`) and import by
  absolute path. `uv sync` installs every dependency group, so `uv run` behaves the same everywhere.
- **NumPy first**, PyTorch when autograd or a real model is needed, `transformers` and
  `sentence-transformers` for real models. `ruff` for lint and format, `pytest` for tests.
- **Tests run offline.** The root `conftest.py` blocks non-local sockets and puts the Hugging Face
  libraries in offline mode. Tests that need the network are marked `network` and deselected by
  default; long ones are marked `slow`.
- **Language models go through `lessons/common/llm.py`**: `ScriptedLLM` (all tests), `LocalLLM`
  (a small open model on CPU), `OpenAICompatibleLLM`, `AnthropicLLM`.
- **Site data goes through `lessons/common/export.py`**: JSON (`aio-data/1`) and raw tensors
  (`aio-tensors/1`), seeded, byte-identical between runs, 5 MB per file and 15 MB per lesson, no
  Git LFS.
- A lesson never imports another lesson.

## Consequences

One environment of a few gigabytes (PyTorch) instead of per-lesson installs. Lessons stay
independent, at the price of repeated code: a lesson keeps its own copy of whatever it teaches, and
only plumbing the reader need not study (recorded replies, the site's random numbers, loading an
embedding model) moves to `lessons/common`. Data in the repository is always reproducible and small
enough for plain git.

## Revisit when

The environment becomes a barrier for learners (then: optional extras per module), or a lesson
truly needs a dataset over the budget (then: download on demand with a checksum).
