# FH status (harness and Python platform; integrator X1 afterwards)

Branch: `claude/project-thread-dj56k0` (this is the trunk) · Updated: 2026-12-29 01:10 Europe/Madrid

## Milestones

| Milestone                                                                           | State                                  |
| ----------------------------------------------------------------------------------- | -------------------------------------- |
| F0 skeleton, `pyproject.toml`, `lessons/common`, root scripts, licences, first docs | done                                   |
| H1 `AGENTS.md` set                                                                  | first version in F0                    |
| H2 `docs/WRITING.md`, `CONTRIBUTING.md`                                             | pending                                |
| H3 lesson doctor                                                                    | pending                                |
| H4 scaffolder, `pnpm check`                                                         | `check` done in F0; scaffolder pending |
| H5 lefthook, editor hook, CI, Pages                                                 | pending                                |
| H6 skills and reviewer agents                                                       | pending                                |
| H7 decision records                                                                 | pending                                |

## Decisions taken without asking

- **Git flow.** Sessions can only push to their own branch and alejandro never authorised pushing
  to `main`, so this branch is the trunk, the integrator merges the other branches into it, and
  `main` gets one pull request in the morning. `docs/PLAN.md` 5.3 was amended.
- **`curriculum.json` at the root** is the machine-readable course map (lesson id, title, block,
  star). The doctor and the scaffolder read it. `web/src/data/curriculum.ts` should import it
  rather than repeat it.
- **One Python environment.** `uv sync` installs the `dev`, `api` and `mcp` groups by default, so
  `uv run` behaves the same everywhere.
- **Tests cannot reach the network.** The root `conftest.py` blocks non-local sockets and sets the
  Hugging Face libraries to offline, except for tests marked `network` run with `AIO_ALLOW_NETWORK=1`.
- **Export formats** `aio-data/1` (JSON with a `meta` block) and `aio-tensors/1` (`.bin` plus
  `.tensors.json` manifest) are defined in `lessons/common/export.py`.
- **`LICENSE-CONTENT`** is a notice that points to the CC BY 4.0 legal code instead of copying it.

## Known gaps

- `LocalLLM`, `OpenAICompatibleLLM` and `AnthropicLLM` are stubs with fixed constructors; block
  B06 implements them.
