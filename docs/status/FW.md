# FW status (web platform, visual kit, reference lesson)

Branch: `claude/project-thread-nncsxd` · Updated: 2026-12-29 10:50 Europe/Madrid

## Milestones

| Milestone                                                                    | State                          |
| ---------------------------------------------------------------------------- | ------------------------------ |
| W0 Astro project, tokens, layouts, base-path helpers, curriculum, course map | done                           |
| W1 design system and kit, `/kit/` gallery, `verify`, `capture`, `shot`       | done                           |
| W1 `docs/DESIGN.md`, `web/src/kit/README.md`, `web/scripts/README.md`        | done                           |
| W2 reference lesson                                                          | done, first review round fixed |
| Exercises in the kit, module tests, saved progress                           | done                           |
| Search (Pagefind)                                                            | done                           |
| Landing page, visual patterns, reference lesson layout                       | moved to FV                    |
| Exercises you program (`/build/gradient-descent/`), Python in the browser    | first one, waiting for review  |

## Lessons

| Lesson                                       | Python | Page | Verify | Media    | Review                         | State |
| -------------------------------------------- | ------ | ---- | ------ | -------- | ------------------------------ | ----- |
| m01_learning_from_data/l01_linear_regression | done   | done | pass   | captured | round 1: 3 must-fix, all fixed | ready |

## Decisions taken without asking

- **New dependencies for the exercises you program** (`web/src/build/`): `pyodide` is CPython for
  the browser, so error messages, tracing and results are real Python's; CodeMirror 6 gives an
  editor that indents, works on phones and can be used with a keyboard and a screen reader. Both
  load only on `/build/` pages.
- **The teacher in those exercises is written by hand**: no model, no key, no cost.

- **Chrome is monochrome; hue always means data.** The seven data colors take most of the color
  wheel, so the site has no accent color: links, buttons and focus rings are ink. See
  `docs/DESIGN.md`.
- **Pieces always sit on the dark instrument surface**, in both themes. The data palette has
  luminous values for instruments and darker ink values for words on light paper. Components use
  the contextual aliases (`--surface`, `--text`, `--c-*`) and work on both.
- **Palette values** were chosen by a search that maximizes the worst color-blind separation over
  all pairs on the instrument surface (ΔE 9.2, contrast at least 4.6:1).
- **Drafts.** `status: draft` keeps a lesson out of a production build; `AIO_DRAFTS=1` (set by
  `verify` and `capture`) and `astro dev` include drafts. A prerequisite that is not built yet is
  printed as plain text instead of a link.
- **`pnpm --dir web run check` is `astro check` plus `svelte-check --threshold error`**, because
  `astro check` does not type-check `.svelte` files.
- **TypeScript ports are tested against the Python export.** The reference lesson's `gd.test.ts`
  reads `web/public/data/<lessonId>/*.json` with `node:fs` and compares step for step. That is
  what allows a piece that recomputes in the browser to carry the "real data" badge.
- **Capture mode hides the transport bar and the control strip**, so films show the picture, the
  caption and the readouts.
- **The reference lesson's interactive data** is the exported dataset; "New data" draws a fresh
  seeded set in the browser with the same recipe as `data.py`.

- **Exercises save on this device only** (`localStorage`, key `aio:progress:v1`). A `Predict` is
  done once the learner commits, right or wrong. A module test passes at 70%.
- **A module gets a test page when one of its lessons has a `questions.ts`**, so sections can add
  questions one lesson at a time.

## Dependencies added (and why)

- `@types/node` (dev): Vitest parity tests read exported JSON with `node:fs`.
- `pagefind` (dev): the search index, built after the site by `pnpm build`. No runtime service.
- `katex` pinned to `^0.16.47`: `rehype-katex` renders with 0.16 markup, and the 0.19 stylesheet
  did not match it (reported by B03).
- `@huggingface/transformers` `^4.4.0`: optional in-browser models, as planned. Load it with a
  dynamic `import()` after a click that states the download size, never at page load.

## Shared files touched (and why)

- `docs/DESIGN.md`, `docs/status/FW.md` (mine by the plan). Nothing else outside `web/` and the
  reference lesson's folders.

## Kit candidates

- The loss map with exact contour ellipses in the reference lesson (`GradientDescentLab.svelte`)
  could become a `ContourMap` if m02/l04 (optimizer race) needs the same picture.

## Known gaps

- svelte-check prints deprecation warnings for `class:`, `use:` and `{@const}` on Svelte 5.63.
  They are warnings only; a kit-wide move to attachments is not done.
- `chart/Tooltip.svelte` flips near the right edge but does not clamp itself; `LineChart` and
  `Scatter` work around it.
- **Private preview.** `node web/scripts/artifact.mjs <folder>` turns the built site into a folder that works from any
  address (relative paths, one script, data packed per module). Used until GitHub Pages is on.
- **Python in lessons (`WriteCode`)** is plain Python. Pyodide has a NumPy build (about 5.5 MB more), which is not
  loaded; PyTorch has none, so training never runs in a page. Only the eight lessons of the "Open a
  GPT" route have an exercise: they wait for alejandro's opinion before the rest get one.
- `aria-live` announcements were checked by reading the region's text, not with a screen reader.

## 30 December 2026: easier math and visible handles

- `Named` and `Grip` in the kit: names in a prompt or a slider label stand out as tags, and what can
  be dragged shows arrowheads before anyone touches it (`docs/DESIGN.md`, "Names and handles").
- "The math you need" keeps vectors, slopes and probabilities, almost without formulas. Matrices,
  derivatives and softmax with their formulas moved to an optional lesson, `m00_start_here/l04_math_in_depth`.
  Links from modules 0, 1, 2 and 4 that need them point there.
- Reviews, must-fix / should-fix / nit: l02 content 3/3/2, 1/1/1, 0/1/2; l04 content 1/1/2, 1/0/2, 0/2/3. Looks: l02 0/4/2, 0/4/3;
  l04 1/5/3, 0/3/4. All must-fix and should-fix findings are fixed, except that the `col 1` tag can cover a number of the axis. Kept on purpose: exercise ids in l04 that say `l02`, so saved answers survive the move.
