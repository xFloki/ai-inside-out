# The kit: rules for writing a component

These rules apply to everything in `web/src/kit/` and to lesson components in
`web/src/lessons/`. The look itself is described in `docs/DESIGN.md`; the live gallery is `/kit/`.

Read these files before writing a component, and copy their patterns:
`Piece.svelte`, `Scene.svelte`, `Slider.svelte`, `Readout.svelte`, `kinds.ts`,
`chart/size.svelte.ts`, `chart/Tooltip.svelte`, `demos/01-piece.demo.svelte`,
`../styles/tokens.css`, `../lib/core/{math,format,rng,paths,data}.ts`.

## Code

- Svelte 5 runes only (`$props`, `$state`, `$derived`, `$effect`, snippets). TypeScript, strict.
- One component per file. The file starts with an HTML comment: what it is, a usage example.
  Every prop is declared in an `interface Props` with a one-line doc comment.
- Imports: `@core/*` for helpers, relative paths between kit files, `@kit` from lessons and demos.
- No new npm dependencies. D3 modules (`d3-scale`, `d3-shape`, `d3-array`, `d3-interpolate`,
  `d3-force`) are for math only; Svelte renders the DOM.
- A view draws exactly what its props say. No `Math.random()` (use `createRng` from
  `@core/rng`), no `Date.now()`, no `setTimeout`/`setInterval` in anything that affects the picture:
  a scene must draw the same frame for the same time value, or capture breaks.
- Animation of data marks is the caller's job, through a `Timeline` value. CSS transitions are
  fine for hover and focus feedback (`var(--t-fast)`); a transition on a mark's geometry or color
  must be switched off under `:global(html.is-capture)`.
- SVG below about 2,000 marks, Canvas 2D above. Measure the container with `ElementSize` and lay
  out in real pixels, so text never scales with the drawing.

## Looks

- **Tokens only.** No hex, `rgb()`, `hsl()` or named colors anywhere in a component.
  - Data: `var(--c-token | --c-vector | --c-attention | --c-param | --c-grad | --c-prob | --c-tool)`,
    plus `--c-neutral`, and `--c-neg` / `--c-pos` for the sign of a value. Components take a
    `kind: ColorKind` prop and resolve it with `kindVar`, `kindMix` (sequential ramp towards the
    surface) and `signMix` (diverging) from `kinds.ts`. A color means its kind, never "series 3".
  - Surface and text: `--surface`, `--surface-raised`, `--surface-sunk`, `--text`, `--text-2`,
    `--text-3`, `--line`, `--line-strong`, `--grid`, `--grid-strong`. They resolve correctly on
    paper and inside an instrument, so a view works in both.
  - Space `--sp-1…9`, radius `--r-ctl` (controls) and `--r-chip` (cells, chips), type sizes
    `--fs-00` (13px) and `--fs-0` (14px) inside instruments.
- **Type.** Everything inside an instrument is `var(--font-mono)` with
  `font-variant-numeric: tabular-nums`; sentence text (captions, prompts) is `var(--font-body)`.
  Sentence case. No all-caps labels. Numbers go through `@core/format` (`fmt`, `fmtPct`, …).
- **Text wears text tokens**, not the series color: a colored swatch or mark next to the label
  carries identity. Identity never rests on color alone: label directly, or add a `Legend`.
- **Marks.** Lines 2px. Markers at least 8px across. A 2px gap (or a 2px `--surface` ring) between
  fills that touch. Bar ends rounded 3–4px. Grid and axes recessive (`--grid`, `--text-3`).
  One axis per chart, never two y-scales.
- **Hover.** Every data view has a hover layer: a tooltip on the mark under the pointer (bars,
  cells, dots) or a crosshair with a tooltip (lines). Hit targets larger than the marks.
- **Width.** Works from 360px to 1100px. No horizontal overflow at 360px.
- **Grid.** Views with their own axes set `<Piece grid={false}>`, so the backdrop does not fight them.
- **Local custom properties** are prefixed with the component's name (`--heatmap-gap`): a bare
  `--gap` leaks into nested components.
- **Keyboard.** Every control is reachable with Tab and operable with the keyboard, with a
  visible focus ring (`outline: var(--focus)`). Give SVG views `role="img"` and an `aria-label`
  that says what is shown.
- **Motion.** It explains a change of state or it is removed. Honor `prefers-reduced-motion`.

## Exercises

Hands-on checks live in `exercises/`. They sit on paper, in the reading column, with
`client:visible` in MDX. Each needs an `id` that is unique on the page (`m03-l02-first-merge`).

| Use          | When the learner should…                                                                                    |
| ------------ | ----------------------------------------------------------------------------------------------------------- |
| `Predict`    | commit to a guess before seeing the result. Best just before a surprise.                                    |
| `OrderSteps` | rebuild a process from memory. Best after a flow diagram or a scene.                                        |
| `FillCode`   | write the one line that matters. One to three blanks, never boilerplate.                                    |
| `Goal`       | work a piece's controls towards a target. It goes in the piece's `readout`, with no client directive.       |
| `Quiz`       | choose between explanations. Wrong options are real misconceptions, each with its own `explanations` entry. |
| `WriteCode`  | write a short function that real Python runs and checks in the page. The task lives in `write.ts`.          |
| `Exercise`   | do something outside the page (run the Python, change it), with a hint and a solution.                      |

A lesson has at least one of the first four, and a `questions.ts` with two or three questions for
the module test (`/<module>/test/`); its format is at the top of `exercises/questions.ts`.

- **Saved progress.** An exercise is done when the learner solves it (`Predict`: when they
  commit). `Shell.svelte` saves that through `exercises/progress.ts`, in this browser only. The key is
  the lesson id without its number, so renumbering lessons keeps the ticks; renaming one does not. The
  root element carries `data-exercise="<id>"`, which is how the page counts its exercises.
- **`WriteCode`.** One per lesson at most, about one mechanism, a dozen lines or fewer. The spec
  (`exercises/write-code.ts`) sits in `web/src/lessons/<lessonId>/write.ts` and never holds an
  expected result: Python runs `solution` on the same `calls`. Every mistake in `mistakes` is a wrong
  program, and `src/build/write-code.test.ts` checks that it is recognized. Only plain Python is
  there: no NumPy and no PyTorch. If the lesson needs them, say so in `limit`.
- **Start away from the goal.** A `Goal` that is already met on load does not complete itself.
- **A new exercise type** renders through `Shell.svelte`, marks answers with `Marks.svelte`
  (shape first, hue second), keeps half-done answers in `sessionStorage` and offers the answer
  only after two failed tries.
- Text props take `backticks` for code. `<code>` and `<pre>` inside an exercise body are restyled
  by the page, so draw a code block with `div` and `span` as `FillCode` does.

## Gallery demo

Each kit component has `demos/NN-name.demo.svelte`. It exports
`meta = { name, group, summary, usage }` from a `<script module>` block (groups: "Frame and time",
"Data views", "Controls", "Prose", "Exercises") and renders the component inside a
`<Piece id="kit-…" data="illustrative">` with realistic, AI-flavored demo data. Exercises
other than `Goal` render straight on paper, in a `max-width: var(--w-text)` wrapper.

## Checking your work

```bash
cd web
pnpm astro check                                   # types
AIO_DRAFTS=1 pnpm astro build                      # or add --outDir /tmp/my-build
node scripts/shot.mjs /kit/ /tmp/kit.png --selector '#piece-kit-heatmap'
node scripts/shot.mjs /kit/ /tmp/kit-360.png --width 360 --theme dark --selector '#piece-kit-heatmap'
```

Open the PNGs and look at them. Fix overlaps, clipped labels and anything that looks off.
