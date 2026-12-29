# AI Inside Out: instructions for agents

A course that explains AI by opening it up. Every lesson has three parts that share one lesson id:
runnable Python (`lessons/`), an interactive page (`web/`), and a README. Humans read
[CONTRIBUTING.md](CONTRIBUTING.md); this file is the map for agents. Keep it short: rules a tool
can enforce live in the tool, details live in `docs/`.

## Map

| Path                                | What it is                                                              | Rules                                  |
| ----------------------------------- | ----------------------------------------------------------------------- | -------------------------------------- |
| `lessons/<module>/<lesson>/`        | From-scratch Python, tests, `export.py`                                 | [lessons/AGENTS.md](lessons/AGENTS.md) |
| `lessons/common/`                   | Seeds, data, export and LLM helpers every lesson uses                   | shared, do not edit                    |
| `web/`                              | Astro + MDX + Svelte site, the kit, lesson pages                        | [web/AGENTS.md](web/AGENTS.md)         |
| `web/public/data/<lessonId>/`       | Data the site shows. **Generated** by `export.py`, never edited by hand |                                        |
| `web/public/media/<lessonId>/`      | GIF, MP4, PNG. **Generated** by `pnpm capture`                          |                                        |
| `curriculum.json`                   | Every module and lesson, its block, its star flag                       | shared, do not edit                    |
| `scripts/`                          | The gate (`check.mjs`), lesson doctor, scaffolder                       | shared, do not edit                    |
| `docs/CONVENTIONS.md`               | The contract: layout, ownership, git, definition of done                | read before working                    |
| `docs/WRITING.md`, `docs/DESIGN.md` | Voice and terminology; visual system and kit                            | read before writing or drawing         |
| `docs/PLAN.md`                      | The full build plan and curriculum                                      | sections 4 to 9                        |
| `docs/status/<block>.md`            | One file per block, written only by its owner                           | keep yours current                     |

A lesson id is `mNN_module/lNN_lesson`, for example `m04_transformer/l05_build_a_gpt`. The same id
names the Python folder, the MDX file, the component folder, the data folder and the media folder.

## Commands (all from the repository root)

```bash
pnpm run setup                      # install everything (note: `pnpm run setup`, not `pnpm setup`)
pnpm new:lesson <lessonId>          # scaffold every file of a lesson from the templates
pnpm check:lesson <lessonId>        # the gate for one lesson: lint, its tests, doctor, build, browser
pnpm check:lesson <lessonId> --fast # same without the site build and browser (inner loop)
pnpm check                          # everything, as CI runs it
pnpm format                         # ruff + prettier
pnpm dev                            # the site at http://localhost:4321/ai-inside-out/
pnpm verify <lessonId>              # load the page in headless Chrome, write screenshots
pnpm capture <lessonId>             # record a star piece to GIF, MP4 and PNG
uv run python -m lessons.<module>.<lesson>.export   # regenerate a lesson's data
uv run pytest lessons/<module>/<lesson>             # one lesson's tests
```

## Rules that are easy to break

1. **Stay in your paths.** A block owns only its lessons' folders and its status file
   (`docs/CONVENTIONS.md`, "Ownership"). Everything else is shared: do not edit it. If something
   shared blocks you, make the smallest fix in a commit of its own (`fix(kit): …`,
   `fix(harness): …`) and note it in your status file.
2. **Git.** Work on your own session branch. Take the trunk often with
   `git fetch origin claude/project-thread-dj56k0 && git merge --no-edit FETCH_HEAD`. Never push to
   `main` or to the trunk, never rebase or force-push. Push only commits that pass
   `pnpm check:lesson`, at least once per finished lesson. Commit messages:
   `feat(B04): sampling playground`.
3. **Real numbers.** Whatever a page shows comes from code in this repo, through `export.py`.
   Anything hand-made for clarity is labeled "illustrative". Exports are seeded and reproducible.
4. **Tests run offline** and in under 60 seconds per lesson. Use `ScriptedLLM`, tiny arrays or
   already-exported data. Mark anything else `slow` or `network`.
5. **Never weaken a gate to get green**: no skipped tests, no loosened doctor rule or budget. If a
   gate still fails after five attempts, record it under "Known gaps" in your status file and move on.
6. **No new dependencies** without a real reason, written in your status file. Do not commit
   changes to `uv.lock` (only the integrator does).
7. **English everywhere, American spelling**, standard ML names (`logits`, `embedding`, `attention`). Claims about
   current products, models or prices are checked with a web search and dated.
8. **Done means the definition of done** in `docs/CONVENTIONS.md`, including looking at the
   screenshots yourself and a review round with zero must-fix findings.

## When you are unsure

Copy the reference lesson, `m01_learning_from_data/l01_linear_regression`: it is the golden
example of structure, naming and tone. Nobody may be available to answer questions: choose the
sensible option, write it down in your status file, and continue.
