# FH status (harness and Python platform; integrator X1 afterwards)

Branch: `claude/project-thread-dj56k0` (this is the trunk) · Updated: 2026-12-29 09:30 Europe/Madrid (freeze)

## Milestones

| Milestone                                                                           | State                                                                  |
| ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| F0 skeleton, `pyproject.toml`, `lessons/common`, root scripts, licenses, first docs | done                                                                   |
| H1 `AGENTS.md` set                                                                  | done                                                                   |
| H2 `docs/WRITING.md`, `CONTRIBUTING.md`                                             | done                                                                   |
| H3 lesson doctor                                                                    | done, with tests of its own (`scripts/tests/`)                         |
| H4 scaffolder, `pnpm check`                                                         | done: Python and web templates (`scripts/templates/`)                  |
| H5 lefthook, edit hook, CI, Pages                                                   | done; CI runs on pull requests and `main` only                         |
| H6 skills and reviewer agents                                                       | done                                                                   |
| H7 decision records                                                                 | done: 0001 to 0009                                                     |
| X1 integration                                                                      | done: every block is merged; one pull request from the trunk to `main` |

## State at the freeze

- 78 of 78 lessons are built and merged. A lesson page says `reviewed` in its front matter once a
  fresh reader found nothing left to fix; the few that say `ready` pass the whole gate but still
  wait for that last reading. List them with `grep -rl "^status: ready" web/src/content/lessons`.
- The full gate passed on the trunk after the last merge.

## Decisions taken without asking

- **Git flow.** Sessions can only push to their own branch and the project owner never authorized pushing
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

- The Claude backend of `lessons/common` and the Agent SDK example were tested with stand-ins,
  never against the real service. `m06/l05_prompting_claude` shows handwritten, labeled replies.
- Nobody has listened to the audio clips of `m09/l06_audio` or tried its microphone with a real one.
- A few MNIST images in the exported data are CC BY-SA 3.0, not CC BY 4.0 like the rest of the
  content (see `docs/status/B12.md`).
- The gate opens pages in Chromium only.
- Links from the README to the site work once the repository is public and Pages is on.
- The repository's `.claude/` skills and agents register once a session works inside the
  repository folder; a session that starts one folder above reads those files directly.

## Added during the night on the project owner's requests (02:35 to 02:45 Madrid)

- Course map: 69 to 78 lessons. New: `m06/l05_prompting_claude` (B11), `m08/l08_agent_graphs` and
  `m08/l09_harness_and_loops` (B14), `m13/c05_secret_word` (B21), module `m14_java_ai` with five
  lessons (B22). New platform block FV (visual layer, shares `web/` with FW).
- Java lessons are first-class (decision 0009): Maven reactor in `lessons/m14_java_ai/`, a
  `java-structure` doctor rule, `mvn test` in the gate and in CI, Java templates in the scaffolder.
- New web dependencies, added by the integrator: `three` and `@types/three`, for the Three.js world
  of the secret word game (the project owner asked for it by name). Imported dynamically by that lesson only.
- `pnpm new:lesson` scaffolds the web side too; the gate reinstalls stale web dependencies.
