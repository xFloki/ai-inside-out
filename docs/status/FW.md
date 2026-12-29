# FW status (web platform, visual kit, reference lesson)

Branch: `claude/project-thread-nncsxd` · Updated: 2026-12-29 01:45 Europe/Madrid

## Milestones

| Milestone                                                                    | State                     |
| ---------------------------------------------------------------------------- | ------------------------- |
| W0 Astro project, tokens, layouts, base-path helpers, curriculum, course map | done                      |
| W1 design system and kit, `/kit/` gallery, `verify`, `capture`, `shot`       | done                      |
| W1 `docs/DESIGN.md`, `web/src/kit/README.md`, `web/scripts/README.md`        | done                      |
| W2 reference lesson                                                          | done, review loop pending |
| Landing page with a live hero piece                                          | next                      |
| Search (Pagefind), run-in-browser Python                                     | not started               |

## Lessons

| Lesson                                       | Python | Page | Verify | Media    | Review  | State |
| -------------------------------------------- | ------ | ---- | ------ | -------- | ------- | ----- |
| m01_learning_from_data/l01_linear_regression | done   | done | pass   | captured | pending | ready |

## Decisions taken without asking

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

## Dependencies added (and why)

- `@types/node` (dev): Vitest parity tests read exported JSON with `node:fs`.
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
- The reference lesson has not been through the reviewer agents yet.
- No Pagefind search and no Pyodide yet.
