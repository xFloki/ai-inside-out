# The site: rules for agents

Read the root [AGENTS.md](../AGENTS.md) first. This file adds what is specific to `web/`: an Astro
site with MDX lesson pages and Svelte 5 islands. It is a map; the rules live next to the code.

## Map

| Path                                             | What it is                                                                       | Who edits it             |
| ------------------------------------------------ | -------------------------------------------------------------------------------- | ------------------------ |
| `src/content/lessons/<lessonId>.mdx`             | A lesson page                                                                    | the lesson's block       |
| `src/lessons/<lessonId>/`                        | Components and helpers used only by that lesson                                  | the lesson's block       |
| `src/lessons/<module>/_shared/`                  | Code shared by the lessons of one module                                         | the module's first block |
| `public/data/<lessonId>/`                        | Data the page shows, written by the lesson's `export.py`                         | generated                |
| `public/media/<lessonId>/`                       | GIF, MP4, PNG written by `pnpm capture`                                          | generated                |
| `src/kit/`                                       | The visual kit: instrument frame, scenes, data views, controls, prose components | shared (FW)              |
| `src/build/`                                     | Exercises you program step by step; see its README                               | shared (FW)              |
| `src/games/`                                     | The base of the 3D games: canvas, loop, theme, scenery; see its README           | shared (FW)              |
| `src/lib/core/`                                  | Paths, data loading, formatting, math, seeded randomness                         | shared (FW)              |
| `src/styles/tokens.css`                          | The design tokens. The only source of color, space and type                      | shared (FW)              |
| `src/data/curriculum.ts`, `src/data/glossary.ts` | Course map (types over `curriculum.json`) and glossary                           | shared (FW)              |
| `src/layouts/`, `src/pages/`, `src/components/`  | Page shells and routes                                                           | shared (FW)              |
| `scripts/`                                       | `verify.mjs`, `capture.mjs`, `shot.mjs`                                          | shared (FW)              |

## Read before you write

- [`src/kit/README.md`](src/kit/README.md): how a component is written and how it must look.
  The live gallery, with every component and its props, is `/kit/` and `/kit/prose/`.
- [`../docs/DESIGN.md`](../docs/DESIGN.md): the visual system and the data palette.
- [`scripts/README.md`](scripts/README.md): the browser check, capture, screenshots, and how to
  work next to other agents (`AIO_DIST`).
- The reference lesson: `src/content/lessons/m01_learning_from_data/l01_linear_regression.mdx`
  and `src/lessons/m01_learning_from_data/l01_linear_regression/`.

## Rules that are easy to break

1. **Imports.** `@kit` and `@kit/prose` for the kit, `@core/*` for helpers, `@lessons/<your id>/…`
   for your own files, `@lessons/<module>/_shared/…` for your module's shared code, `@/games/…` for a
   3D game. Nothing from
   another lesson, nothing from `src/pages` or `src/layouts`.
2. **Tokens only.** No hex, `rgb()`, `hsl()` or named colors. A data color means its kind (token,
   vector, attention, parameter, gradient, probability, tool), never "series 3".
3. **Base path.** The site is served under `/ai-inside-out`. Links, assets and data go through
   `href()`, `lessonHref()`, `asset()`, `dataUrl()`, `mediaUrl()` from `@core/paths` and
   `loadData()` / `loadTensors()` from `@core/data`. Never a hard-coded `/…` path, never
   `import.meta.env.BASE_URL`.
4. **Scenes are functions of time.** No `Date.now()`, timers or `Math.random()` in anything that
   affects the picture; animate through a `Timeline`. Otherwise scrubbing and capture break.
5. **Svelte 5 runes**, TypeScript strict, one component per file, PascalCase file names.
6. **Every piece** sits in a `Piece` frame with a title, a "try this" line, a reset, a
   "real data", "scripted model" or "illustrative" badge and a link to the code that produced its data, works from
   360 px to 1100 px, in the dark theme, with the keyboard, and with reduced motion.
7. **Nothing from other hosts at runtime**: no CDN scripts, fonts or data.
8. **Drafts.** A page with `status: draft` is left out of the production build. `pnpm verify`
   and `pnpm capture` build with drafts included.

## Commands

```bash
pnpm dev                              # from the repo root: http://localhost:4321/ai-inside-out/
pnpm check:lesson <lessonId>          # the gate: types, tests, doctor, browser check, screenshots
pnpm verify <lessonId>                # browser check and screenshots only → web/.verify/<lessonId>/
pnpm capture <lessonId>               # film a piece → web/public/media/<lessonId>/
node web/scripts/shot.mjs /kit/ /tmp/kit.png --selector '#piece-kit-heatmap'   # one screenshot
```

The lesson doctor checks rules 1, 2, 3, 5 and 7 (`node scripts/check-lessons.mjs --rules`); the
browser check catches console errors, pieces that do not hydrate, overflow and broken links.
Open the screenshots yourself: a passing check does not mean the page looks right.
