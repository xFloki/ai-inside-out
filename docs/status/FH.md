# FH status (harness and Python platform; integrator X1 afterwards)

Branch: `claude/project-thread-dj56k0` (this is the trunk) · Updated: 2026-12-29 01:20 Europe/Madrid

## Milestones

| Milestone                                                                           | State                                                                                   |
| ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| F0 skeleton, `pyproject.toml`, `lessons/common`, root scripts, licenses, first docs | done                                                                                    |
| H1 `AGENTS.md` set                                                                  | root and `lessons/` done; `web/AGENTS.md` is written by FW with the kit                 |
| H2 `docs/WRITING.md`, `CONTRIBUTING.md`                                             | done                                                                                    |
| H3 lesson doctor                                                                    | done: 29 rules, 59 tests of its own                                                     |
| H4 scaffolder, `pnpm check`                                                         | done: Python and web templates (`scripts/templates/`)                                   |
| H5 lefthook, edit hook, CI, Pages                                                   | done; CI runs on pull requests and `main` only                                          |
| H6 skills and reviewer agents                                                       | done                                                                                    |
| H7 decision records                                                                 | done: 0001 to 0008                                                                      |
| X1 integration                                                                      | running: `scripts/integrate.mjs`, `scripts/build-readme.mjs`, `scripts/check-links.mjs` |

## Merged into the trunk so far

FW (W0, first kit commits), B01, B03, B06, B07 (Python sides). Waiting on a green doctor: B02, B05.

## Decisions taken without asking

- **Git flow.** Sessions can only push to their own branch and alejandro never authorized pushing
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
- **American spelling everywhere** (decision 0008), enforced by the doctor in finished lessons.
- **CI runs on pull requests and `main`, not on thread branches**, to save Actions minutes on a
  private repository. The gate is run locally by every thread and by the integrator after merges.
- **The edit-time hook reports instead of reformatting** (except `ruff format` on Python), because
  reformatting a file under an agent makes its next edit miss.

## Known gaps

- `LocalLLM`, `OpenAICompatibleLLM` and `AnthropicLLM` are stubs with fixed constructors; block
  B06 implements them.
- The repository's `.claude/` skills and agents register once a session works inside the
  repository folder; a session that starts one folder above may not have them at first, so
  `AGENTS.md` tells threads to read those files directly when they are missing.
- `docs/DESIGN.md` is linked from the docs but has not arrived from FW yet; the Markdown link
  check in `pnpm check` stays red until it does (and until the reference lesson's GIF is captured).

## Added during the night on alejandro's requests (02:35 to 02:45 Madrid)

- Course map: 69 to 78 lessons. New: `m06/l05_prompting_claude` (B11), `m08/l08_agent_graphs` and
  `m08/l09_harness_and_loops` (B14), `m13/c05_secret_word` (B21), module `m14_java_ai` with five
  lessons (B22). New platform block FV (visual layer, shares `web/` with FW).
- Java lessons are first-class (decision 0009): Maven reactor in `lessons/m14_java_ai/`, a
  `java-structure` doctor rule, `mvn test` in the gate and in CI, Java templates in the scaffolder.
- New web dependencies, added by the integrator: `three` and `@types/three`, for the Three.js world
  of the secret word game (alejandro asked for it by name). Imported dynamically by that lesson only.
- `pnpm new:lesson` scaffolds the web side too; the gate reinstalls stale web dependencies.
