# FV status (visual layer: prose patterns, lesson shell, landing page)

Branch: `claude/project-thread-najmzu` · Updated: 2026-12-29 23:45 Europe/Madrid

Started on the project owner's request of 02:42: the site should have life and movement and not read as a
long column of markdown. FV shares `web/` with FW; the split is below.

## Milestones

| Milestone                                                                                  | State      |
| ------------------------------------------------------------------------------------------ | ---------- |
| Research on visual teaching (`docs/research/visual-teaching.md`)                           | done       |
| Paper patterns in `web/src/kit/prose/`, gallery `/kit/patterns/`, guide `docs/PATTERNS.md` | done       |
| Lesson shell: header, what is inside, progress line, section rail (`layouts/Lesson.astro`) | done       |
| Landing page with a live piece on real GPT-2 data, three ways, piece gallery, palette      | done       |
| Reference lesson page rebuilt with the patterns, FW exercises placed, two reviews applied  | done       |
| Module pages with captured pieces (`lib/films.ts`, `components/FilmThumb.astro`)           | done       |
| Patterns into the lesson template, conventions and doctor (with FH)                        | done by FH |
| Modules 0, 1 (l02, l03), 2 (l01 to l05), 4 (l01 to l04) and 14 (l01, l02) on the patterns  | done       |
| Other finished lessons brought to the new level (with their blocks)                        | done       |
| The opened model in 3D on the landing page, in small in every lesson header                | done       |
| Calmer frame: fewer lines in pieces, headings, course map and site header                  | done       |

## Who edits what in `web/` (agreed with FW, 02:45)

- FV: `kit/prose/` pattern components (Spread, Walkthrough, WalkStep, KeyIdea, Tiles, Tile, Tabs,
  Tab, Formula, Pipeline, Sketch, Stats, Stat, Recap, DrawOnce), `pages/index.astro`,
  `pages/kit/patterns.astro`, `components/landing/`, the "Paper patterns" section at the end of
  `styles/base.css`, the header, progress line and section rail in `layouts/Lesson.astro`.
- FW: `Piece`, `Scene`, `Timeline`, data views, controls, `Quiz`, `Exercise`, `kit/exercises/`,
  scripts, glossary, curriculum, search, `CourseMap.astro`, `SiteHeader.astro`.
- The reference lesson's `.mdx` goes to FV once FW has applied its review fixes; FW keeps the
  three piece components.

## Decisions taken without asking

- **One kind of motion on paper.** `docs/DESIGN.md` forbids entrance effects. The project owner asked for
  movement, so diagrams (and only diagrams) may draw themselves once, in reading order, when
  first seen. Text and layout never animate. Written down in `docs/PATTERNS.md`.
- **No drawing motion in automated browsers**, so `pnpm verify` screenshots show finished
  drawings. `?draw=1` turns it on.
- **Colored math is a component, not a site-wide macro.** `Formula` renders KaTeX at build time
  with `\k<kind>{…}` macros. Inline `$…$` math is unchanged, so nothing in the Astro config moved.
- **The landing hero uses real numbers**: the "pronoun" preset and next-token probabilities
  exported by `m04_transformer/l01_attention_intuition` and the layer exported by
  `l02_self_attention`. The build fails with a clear message if those files disappear. The cells
  drawn under each token are a drawing of a vector, not values; the caption gives its size.
- **The piece gallery on the landing page lists nothing by hand.** It shows the built lessons
  that have a captured poster in `web/public/media/`.
- **What is inside a lesson is counted from its MDX**: islands that are not checks are pieces,
  `CodeFromRepo` tags are listings, `Quiz`/`Exercise`/`Predict`/`OrderSteps`/`FillCode` tags are
  questions.
- **No margin notes.** A floated note collides with pieces that break out of the column; `Spread`
  with `ratio="text"` does the same job safely.

## Dependencies added (and why)

- none

## Shared files touched (and why)

- `web/src/styles/base.css`: one appended section, "Paper patterns".
- `web/src/kit/prose/index.ts`: appended exports.
- `web/src/layouts/Lesson.astro`: header, progress line, section rail, next-lesson summary.
- `web/src/styles/tokens.css`: light `--ink-3` darkened to `#616b77` (4.6:1 on paper; it was 3.7:1).
- `web/src/styles/base.css`: `pre > code` no longer shrinks twice, so listings are 12 to 14px.
- `web/src/styles/base.css`: soft edge on listings that scroll sideways; sketch labels grow on
  phones by as much as the drawing shrinks (12 to 16 units, set by `Sketch` from its viewBox), and
  `Sketch` moves a label that would leave the drawing back inside it. Code in table cells is not
  split inside a word.
- `web/src/layouts/Lesson.astro`: the section rail no longer covers pieces; the question count
  includes goals inside pieces and leaves out open exercises.
- `web/src/kit/LineChart.svelte`: no end dot when the chart has a cursor and no line names (it
  read as a second cursor).
- `web/src/lessons/m04_transformer/_shared/stepping.svelte.ts` (B03): pressing "Next step" quickly
  went back one step; fixed, with a test.
- `web/src/pages/index.astro`: replaced FW's placeholder (agreed).

## Review of the reference lesson

One round with `lesson-reviewer` (0 must-fix) and `visual-reviewer` (2 must-fix, both fixed: code
size, sketch labels on phones). Findings inside the three piece components went to FW.

## Review of the converted lessons

Every converted lesson had one round with both reviewers; all must-fix findings are fixed. No
second round was run, so the fixes themselves were checked only by `pnpm verify` and by eye.

Module 2 (l01 to l03): six reports, 6 must-fix findings, all applied, and the should-fix ones too. Some
nits were left.

Module 2 (l04, l05) and module 14 (l01, l02): eight reports, one round per page. Must-fix findings on the
pages are fixed; those in pieces, Python and Java went to Momento and Moka, who report them fixed.

A later fresh review of the reference lesson (Delta) found one false claim in a quiz: that points more
spread along x always lower the largest learning rate. Fixed and checked, and the clip was recorded again.

## Clips with their own capture settings

All 34 clips were recorded again on 29 December with the calmer frame. `pnpm capture <lessonId> --piece <id>`
is enough for 28 of them. These six show the wrong moment without extra flags:

| Piece                                     | Flags                       |
| ----------------------------------------- | --------------------------- |
| m03 tokenization, `bpe-training`          | `--to 7.5`                  |
| m05 interpretability, `logit-lens`        | `--poster 6.9`              |
| m06 structured output, `grammar-mask`     | `--from 41.6 --poster 47.4` |
| m06 context engineering, `context-window` | `--to 8 --poster 5.9`       |
| m09 diffusion, `denoising-lab`            | `--poster 13.9`             |
| m09 latent diffusion, `guided-paths`      | `--poster 6.9`              |

## Known gaps

- m04 l03, accuracy chart: colors tell four methods apart, which `docs/DESIGN.md` discourages.
- m04 l02, scene on phones: its height changes from step to step.
- The progress line needs CSS scroll-driven animations (Chrome 115, Safari 26, Firefox 159);
  older browsers do not show it.
- `Pipeline` has no branches. A flow with a decision in it needs `FlowDiagram`.
