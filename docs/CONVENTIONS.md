# Conventions

The contract every contributor, human or agent, works under. It is the current form of sections 4
to 6 of [PLAN.md](PLAN.md); where the two differ, this file wins. Whatever a tool can check is
checked by `pnpm check` (see [the gate](#the-gate)), so this file explains the rules rather than
policing them.

## 1. One lesson id, everywhere

A lesson id is `mNN_module/lNN_lesson` (capstones use `cNN_`), for example
`m04_transformer/l05_build_a_gpt`. Folder names are valid Python identifiers. The page URL drops the
prefixes and turns `_` into `-`: `/transformer/build-a-gpt/`. The full list of ids, with the block
that owns each one, is [`curriculum.json`](../curriculum.json). That file is the only copy of the course
map: the site reads it through `web/src/data/curriculum.ts`, the scripts through `scripts/lib/curriculum.mjs`.

| What                                            | Where                                    |
| ----------------------------------------------- | ---------------------------------------- |
| Python code, tests, export script, README       | `lessons/<lessonId>/`                    |
| Lesson page                                     | `web/src/content/lessons/<lessonId>.mdx` |
| Components and helpers used only by that lesson | `web/src/lessons/<lessonId>/`            |
| Code shared by the lessons of one module        | `web/src/lessons/<module>/_shared/`      |
| Data the page shows (generated)                 | `web/public/data/<lessonId>/`            |
| Captured GIF, MP4, PNG (generated)              | `web/public/media/<lessonId>/`           |

Do not name any file or folder `code` (it shadows a standard-library module).

## 2. Repository layout

```
ai-inside-out/
├── README.md  AGENTS.md  CLAUDE.md  CONTRIBUTING.md  LICENSE  LICENSE-CONTENT
├── curriculum.json            the course map: every module and lesson, its texts, block and star
├── package.json               root scripts only; delegates to web/ and uv
├── pyproject.toml  uv.lock    one Python project for all lessons
├── conftest.py                shared test setup (offline tests, tmp_data_dir fixture)
├── lefthook.yml  .editorconfig  .gitignore  .gitattributes  .prettierrc.json
├── .github/workflows/         ci.yml, pages.yml
├── .claude/                   settings.json (hooks), skills/, agents/
├── docs/                      PLAN, CONVENTIONS, DESIGN, WRITING, decisions/, status/
├── scripts/                   check.mjs, check-lessons.mjs (lesson doctor), new-lesson.mjs, build-readme.mjs and readme_board.py (the root README), templates/
├── lessons/                   the Python package (module 14 is Java: a Maven reactor)
│   ├── common/                seeds.py, data.py, export.py, llm.py
│   └── m04_transformer/
│       ├── __init__.py  README.md
│       └── l05_build_a_gpt/   __init__.py, README.md, model.py …, export.py, test_*.py
└── web/                       self-contained Astro project (its own package.json and lockfile)
    ├── scripts/               verify.mjs, capture.mjs
    ├── public/data/  public/media/
    └── src/                   content/lessons/, lessons/, kit/, lib/core/, data/, layouts/, pages/, styles/
```

## 3. Ownership

Work is split into blocks (`FH`, `FW`, `FV`, `B01` … `B23`, `X1`); one thread owns one block.
`curriculum.json` says which block owns which lesson.

- **A block owns exactly these paths** for each of its lesson ids: `lessons/<lessonId>/**`,
  `web/src/content/lessons/<lessonId>.mdx`, `web/src/lessons/<lessonId>/**`,
  `web/public/data/<lessonId>/**`, `web/public/media/<lessonId>/**`, plus its own
  `docs/status/<block>.md`. The first block listed for a module in `curriculum.json` also owns
  that module's `lessons/<module>/README.md` and `web/src/lessons/<module>/_shared/`.
- **Three blocks own more than lessons.** B22 owns all of `lessons/m14_java_ai/` (the Maven parent
  and its `common` module). FV, the visual layer, shares `web/` with FW: prose patterns, the lesson
  shell, the landing page, `docs/PATTERNS.md`. FW keeps pieces, scenes, data views, controls and
  exercises. The two agree changes to a shared file between themselves.
- **Everything else is shared.** `web/` outside lesson paths belongs to block FW; the rest of the
  repository belongs to block FH (later the integrator, X1). A section thread does not edit shared files.
- **There is no registry to edit.** Navigation, the course map and "next lesson" links are
  generated from the content collection and the curriculum. A lesson exists when its MDX exists.
- **Missing something from the kit?** Build it inside your lesson folder and list it under "Kit
  candidates" in your status file. The integrator promotes components that repeat.
- **A shared bug blocks you?** Make the smallest fix in a commit that contains nothing else
  (`fix(kit): …` or `fix(harness): …`) and note it under "Shared files touched" in your status file.
- **No block waits for another block.** If lesson A wants data from lesson B's model, lesson A
  exports its own small version and links to B.

`node scripts/check-lessons.mjs --block B04` fails when the branch changes a file outside B04's paths.

## 4. Dependencies and generated files

- npm and Python dependencies are fixed by the foundation blocks. Adding one needs a real reason,
  written under "Dependencies added" in your status file.
- `uv.lock` is committed by the integrator only. If `uv` changes it in your checkout, do not commit
  that change. On a `web/pnpm-lock.yaml` conflict, take the trunk's version and reinstall.
- **Data budgets:** JSON for small data; `.bin` plus a `.tensors.json` manifest for weights. At
  most 5 MB per file and 15 MB per lesson. No Git LFS.
- **Every data file is reproducible** with `uv run python -m lessons.<module>.<lesson>.export`,
  seeded, and byte-identical from run to run. Never edit files under `web/public/data/` by hand.
- **Media budgets:** each GIF under 4 MB (at most 8 s, 12 fps, 720 px wide).

### Data formats

Written by `lessons/common/export.py`, read by the site's data helpers.

`<name>.json`, format `aio-data/1`:

```json
{
  "meta": {
    "format": "aio-data/1",
    "lesson": "m04_transformer/l05_build_a_gpt",
    "generator": "lessons.m04_transformer.l05_build_a_gpt.export",
    "seed": 0
  },
  "data": { "…": "your payload" }
}
```

`<name>.bin` with `<name>.tensors.json`, format `aio-tensors/1`. Arrays are raw little-endian
values, back to back, each starting on a 4-byte boundary so the browser can view them in place:

```json
{
  "meta": { "format": "aio-tensors/1", "lesson": "…", "generator": "…", "seed": 0 },
  "file": "weights.bin",
  "byteLength": 3340288,
  "littleEndian": true,
  "tensors": { "wte": { "dtype": "float32", "shape": [65, 128], "offset": 0, "byteLength": 33280 } }
}
```

`dtype` is one of `float32`, `int8`, `uint8`, `int16`, `int32`.

## 5. Git

- **The trunk is the branch `claude/project-thread-dj56k0`** while the course is first being built.
  Nobody pushes to `main`; it receives the trunk through a pull request. Only the integrator
  pushes to the trunk.
- **Every thread works on and pushes to its own branch.** Take the trunk at the start, before
  each lesson and before each push:
  `git fetch origin claude/project-thread-dj56k0 && git merge --no-edit FETCH_HEAD`.
- **The integrator merges thread branches into the trunk** whenever a branch has a finished
  milestone or lesson. It merges whatever is on the branch, so push only commits that pass
  `pnpm check:lesson <lessonId>`. Your first commit creates `docs/status/<block>.md`, which tells
  the integrator whose branch it is.
- **Merge; never rebase or force-push.** Small commits, [Conventional Commits](https://www.conventionalcommits.org/)
  with the block as scope: `feat(B04): sampling playground`, `fix(kit): heatmap legend overflow`,
  `docs(B04): status`. Push at least once per finished lesson.
- Once the first build is merged, `main` is the trunk and changes arrive as pull requests
  (see [CONTRIBUTING.md](../CONTRIBUTING.md)).

## 6. Language and naming

- All prose, comments, identifiers and UI text are in English, with American spelling (tokenization,
  color), so prose matches identifiers and papers.
- Standard ML names for standard things (`logits`, `embedding`, `attention`, `d_model`), so the
  code maps onto papers and libraries.
- Voice: second person, direct, concrete numbers, no hype. Define a term the first time it appears
  and link it to the glossary with the `Term` component. Details in [WRITING.md](WRITING.md).
- Claims about current products, models or prices are checked with a web search and dated ("as of
  December 2026"). Papers are cited with title, authors and year, and an arXiv id only when verified.

## 7. Anatomy of a lesson

One idea per lesson, 900 to 1,800 words. The page has these sections, in this order (the lesson
doctor checks the headings):

1. **Hook**: one question and the star piece, playable immediately.
2. **The idea in one sentence.**
3. **Intuition**: one concrete example with small numbers.
4. **Inside**: the mechanism step by step, with math and a scene or figure.
5. **Code**: from scratch (shown with `CodeFromRepo`), then "with real libraries".
6. **Pitfalls**: common mistakes and nuances.
7. **Check yourself**: 3 to 5 items. At least one is hands-on, on this section or beside the idea it
   tests: `Predict`, `OrderSteps`, `FillCode`, or a `Goal` inside a piece (all from `@kit`).
   `Quiz` and `Exercise` complete the set.
8. **Go deeper**: verified papers and resources.

**Optional topics.** Something that is nice to know but that no later lesson, quiz or exercise needs
goes in an `Optional` section beside the idea it belongs to: folded, at most two a page and 300 words
each, not counted in the page's words. A topic too big for that, and worth it, is an optional lesson at
the end of its module: `"optional": true` in `curriculum.json`. If you are not sure that something is
needed, it is optional.
The site labels it "Nice to know". "Next" passes it by, the module test, the counts and the times
leave it out, and it needs no `questions.ts`. No main lesson and no route may depend on it.

**Not a wall of text.** The page follows [PATTERNS.md](PATTERNS.md): the idea sentence in a
`KeyIdea`, the steps of a mechanism in a `Walkthrough`, the main formula in a `Formula`, pitfalls in
`Tiles`. **Any process with more than two steps gets a diagram** (`Pipeline` on the page,
`FlowDiagram` or a `Scene` in a piece); a paragraph that lists steps is not enough.

**Module test.** `web/src/lessons/<lessonId>/questions.ts` adds two or three questions to the test at
the end of the module. They are not the page's own quizzes: the test asks whether the idea
transfers. Copy the one in the reference lesson.

Links to other lessons use `LessonLink` from `@kit/prose`, never `lessonHref()` or a relative path:
it stays plain text until the target page is published, so no page ships a dead link.

Frontmatter: `title`, `summary`, `module`, `order`, `block`, `level` (`intro` | `core` |
`advanced`), `prerequisites` (lesson ids), `status` (`draft` | `ready` | `reviewed`), `updated`.

Every interactive piece has a title, a one-line "try this" prompt, keyboard-reachable controls, a
reset button, a badge that says "real data", "scripted model" or "illustrative" (DESIGN.md says when),
and a link to the code that produced its data. Components use the design tokens only, never raw color values. The data palette gives
one color to one kind of thing across the whole course (see [DESIGN.md](DESIGN.md)).

Code shown on a page is never pasted: `CodeFromRepo` reads a named region of the real file under
`lessons/`, marked with `# region: name` and `# endregion`.

## 8. Definition of done

A lesson is done when all of these hold. `pnpm check:lesson <lessonId>` checks the first five.

1. `ruff check` and `ruff format --check` pass; `pytest lessons/<lessonId>` passes offline in
   under 60 s (longer tests are marked `slow`).
2. `astro check`, Vitest and `astro build` pass.
3. The lesson doctor passes (structure, ownership, tokens-only colors, base-path-safe links, data budgets).
4. `pnpm verify <lessonId>` passes: the page loads in headless Chrome with no console errors,
   every island hydrates, and screenshots exist for desktop, 360 px mobile and dark theme.
5. Star pieces have captured media, and the lesson README embeds the GIF.
6. You have opened the screenshots yourself and fixed what looks wrong.
7. The review loop ended with zero must-fix findings (see the `review-lesson` skill).
8. `docs/status/<block>.md` is up to date.

## 9. The gate

| Command (from the repo root)          | What it runs                                                         |
| ------------------------------------- | -------------------------------------------------------------------- |
| `pnpm check:lesson <lessonId> --fast` | ruff, prettier, that lesson's tests, lesson doctor                   |
| `pnpm check:lesson <lessonId>`        | the above, plus `astro check`, Vitest, `astro build`, browser verify |
| `pnpm check`                          | everything for every lesson; this is what CI runs                    |
| `pnpm lint` / `pnpm format`           | static checks only / fix what can be fixed                           |

Steps that cannot run yet are reported as skipped, and a lesson is not done while a step is
skipped. The same checks run in three places: on commit (lefthook), in CI, and by hand.

**Loop rule.** Run the gate, fix, repeat. If the same check still fails after five rounds, stop,
record it under "Known gaps" in your status file, and move on. Never skip a test, loosen a doctor
rule or raise a budget to get green.

Root script names are fixed: `setup`, `dev`, `build`, `check`, `check:lesson`, `new:lesson`,
`verify`, `capture`, `test:py`, `test:web`, `lint`, `format`. They delegate to `web/package.json`
scripts named `dev`, `build`, `check`, `test`, `verify`, `capture` and `format`.

## 10. Environment variables

| Variable                                                        | Meaning                                                             | Default                                      |
| --------------------------------------------------------------- | ------------------------------------------------------------------- | -------------------------------------------- |
| `AIO_LLM`                                                       | Backend for `get_llm()`: `scripted`, `local`, `openai`, `anthropic` | `scripted`                                   |
| `AIO_LOCAL_MODEL`                                               | Hugging Face model id for `LocalLLM`                                | `Qwen/Qwen3-0.6B`                            |
| `AIO_OPENAI_BASE_URL`, `AIO_OPENAI_MODEL`, `AIO_OPENAI_API_KEY` | OpenAI-compatible endpoint                                          | Ollama on localhost                          |
| `ANTHROPIC_API_KEY`, `AIO_ANTHROPIC_MODEL`                      | Claude API                                                          | unset                                        |
| `AIO_CACHE_DIR`                                                 | Downloads and checkpoints                                           | `.cache/`                                    |
| `AIO_DATA_DIR`                                                  | Where exports are written                                           | `web/public/data/`                           |
| `AIO_ALLOW_NETWORK`                                             | `1` lets tests marked `network` reach the internet                  | unset                                        |
| `SITE_URL`, `BASE_PATH`                                         | Where the site is hosted                                            | `https://xfloki.github.io`, `/ai-inside-out` |
