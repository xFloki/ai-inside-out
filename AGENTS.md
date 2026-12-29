# AI Inside Out: instructions for agents

A course that explains AI by opening it up. Every lesson has three parts that share one lesson id:
runnable Python (`lessons/`), an interactive page (`web/`), and a README. Humans read
[CONTRIBUTING.md](CONTRIBUTING.md); this file is the map for agents. Keep it short: rules a tool
can enforce live in the tool, details live in `docs/`.

## Map

| Path                                | What it is                                                               | Rules                                  |
| ----------------------------------- | ------------------------------------------------------------------------ | -------------------------------------- |
| `lessons/<module>/<lesson>/`        | From-scratch Python, tests, `export.py` (module 14: Java, Maven)         | [lessons/AGENTS.md](lessons/AGENTS.md) |
| `lessons/common/`                   | Seeds, data, export and LLM helpers every lesson uses                    | shared, do not edit                    |
| `web/`                              | Astro + MDX + Svelte site, the kit, lesson pages                         | [web/AGENTS.md](web/AGENTS.md)         |
| `web/public/data/<lessonId>/`       | Data the site shows. **Generated** by `export.py`, never edited by hand  |                                        |
| `web/public/media/<lessonId>/`      | GIF, MP4, PNG. **Generated** by `pnpm capture`                           |                                        |
| `curriculum.json`                   | Every module and lesson, its block, its star flag                        | shared, do not edit                    |
| `scripts/`                          | The gate (`check.mjs`), lesson doctor, scaffolder                        | shared, do not edit                    |
| `docs/CONVENTIONS.md`               | The contract: layout, ownership, git, definition of done                 | read before working                    |
| `docs/WRITING.md`, `docs/DESIGN.md` | Voice and terminology; visual system and kit                             | read before writing or drawing         |
| `docs/PATTERNS.md`                  | How a page gets its rhythm: walkthroughs, flows, colored formulas, tiles | read before writing a page             |
| `docs/PLAN.md`                      | The full build plan and curriculum                                       | sections 4 to 9                        |
| `docs/status/<block>.md`            | One file per block, written only by its owner                            | keep yours current                     |

A lesson id is `mNN_module/lNN_lesson`, for example `m04_transformer/l05_build_a_gpt`. The same id
names the Python folder, the MDX file, the component folder, the data folder and the media folder.

## Commands (all from the repository root)

```bash
pnpm run setup                      # install everything and the commit hook (`pnpm run setup`, not `pnpm setup`)
pnpm new:lesson <lessonId>          # scaffold every file of a lesson: code, tests, page and a working piece
pnpm new:lesson --list Bxx          # the lesson ids of a block
pnpm check:lesson <lessonId> --fast # inner loop: lint, that lesson's tests, lesson doctor
pnpm check:lesson <lessonId> --block Bxx   # before pushing: adds site build, browser check, ownership
pnpm check                          # everything, as CI runs it
pnpm format                         # ruff + prettier
pnpm dev                            # the site at http://localhost:4321/ai-inside-out/
pnpm verify <lessonId>              # load the page in headless Chrome, write screenshots
pnpm capture <lessonId>             # record a star piece to GIF, MP4 and PNG
uv run python -m lessons.<module>.<lesson>.export   # regenerate a lesson's data
uv run pytest lessons/<module>/<lesson>             # one lesson's tests
node scripts/check-lessons.mjs --rules              # what the lesson doctor checks
```

## How work is done here

| To do this                             | Follow                                                                                                       |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Build a lesson, start to finish        | skill `build-lesson` (`.claude/skills/build-lesson/SKILL.md`)                                                |
| Review a lesson                        | skill `review-lesson`, which launches the agents `lesson-reviewer` and `visual-reviewer` (`.claude/agents/`) |
| Capture GIFs and video of a star piece | skill `capture-media`                                                                                        |

Every lesson goes through the review loop: this repository asks you to launch those two reviewer
agents for each lesson you finish. If a skill or agent is not registered in your session (for
example because the session started outside the repository folder), read its file and follow it;
for an agent, start a general-purpose agent whose whole prompt is "Read
`.claude/agents/<name>.md` and follow it exactly for lesson `<lessonId>`".

## Rules that are easy to break

1. **Stay in your paths.** A block owns only its lessons' folders and its status file
   (`docs/CONVENTIONS.md`, "Ownership"). Everything else is shared: do not edit it. If something
   shared blocks you, make the smallest fix in a commit of its own (`fix(kit): …`,
   `fix(harness): …`) and note it in your status file.
2. **Git.** Work on your own session branch. Take the trunk often with
   `git fetch origin claude/project-thread-dj56k0 && git merge --no-edit FETCH_HEAD`. After a merge, `pnpm check`
   reinstalls the site's dependencies by itself when they changed; `pnpm dev` does not, so run
   `pnpm run setup` if the dev server breaks. Never push to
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

## Learned the hard way

Mistakes that reviewers or the gate found in several blocks. Add one when it happens twice.

- **Check the "why", not only the number.** The most common must-fix was an explanation that
  sounded right and was false, most often in a quiz `explain`. Before you write "because", "never",
  "always" or "needs", run the experiment that could prove it wrong, on the exported data or in a
  test. If you cannot check it, say less.
- **Do your own "try this".** Follow every prompt and exercise on the finished page. Several asked
  for something the piece could not do, or marked a second correct answer as wrong.
- **"Real data" is a promise.** It means every number on screen comes from the export or from a
  port tested against it. One hard-coded value makes the piece "illustrative". If a
  scripted model plays the language model, the badge is `data="scripted"`.
- **Run a new test ten times** if it involves threads, a server, time or sampling. Tests and pieces
  that failed one time in five or seven passed their first check.
- **Look at exit codes.** `command | tail` hides a failure. Read the summary before you commit.
- **Few heavy things at once.** Run one model at a time, and two reviewers at most, each with its
  own scratch folder (`AIO_DATA_DIR`, `AIO_DIST`). Two site builds or type checks at once in one checkout
  can still collide, because they share Astro's content store: if one fails alone, run it again alone.

## Changing blocks

An offer from alejandro (2026-12-29): if you think your block would go better with another thread,
say so in your own thread, with the reason and the block you would rather have. The coordinator
asks who would swap and brings it to alejandro. Until a swap is agreed, keep your block.

## When you are unsure

Copy the reference lesson, `m01_learning_from_data/l01_linear_regression`: it is the golden
example of structure, naming and tone. Nobody may be available to answer questions: choose the
sensible option, write it down in your status file, and continue.
