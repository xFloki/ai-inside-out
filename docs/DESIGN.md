# Design

The visual system of AI Inside Out and the kit that implements it. Read this before you draw
anything. The rules for writing a component are in
[`web/src/kit/README.md`](../web/src/kit/README.md); the live gallery with every component is
`/kit/` and `/kit/prose/` on the site (`pnpm dev`, then `/ai-inside-out/kit/`).

The tokens live in one file, [`web/src/styles/tokens.css`](../web/src/styles/tokens.css). If this
document and that file disagree, the file is right and this document needs fixing.

## The idea: paper and instruments

The site has two surfaces and the contrast between them is its identity.

- **Paper** is the page. Prose is set like a technical book: a serif for headings, a very legible
  sans for body text, a reading column of about 68 characters, hairline rules, nearly square
  corners. Paper is calm so that the reader can think. A line is drawn only where space is not
  enough.
- **Instruments** are where things happen. Every interactive piece sits in a dark framed panel
  with a plain title and controls that feel physical. Nothing divides it inside: space separates
  the title, the picture and the controls, not lines. An instrument looks the same in the light and
  the dark theme; in the dark theme a thin edge keeps it apart from the page.

Three rules follow from this and decide most questions:

1. **Chrome is monochrome. Hue always means data.** Navigation, buttons, links, rules and focus
   rings are ink on paper (or light on instrument). The only hues on the site are the seven data
   colors below, so a color on screen always tells you what kind of thing you are looking at.
2. **The instrument is the one loud object.** It is the only thing with a large radius, a shadow
   and a dark fill. Nothing on paper competes with it: no cards with shadows, no colored callout
   boxes, no gradients, no decorative icons.
3. **Motion explains a change of state, or it is removed.** A scene's picture is a function of
   its time value, which the learner can play, pause, step and scrub.

## Color

### Surfaces

| Token                                          | Light page                      | Dark page | Use                                     |
| ---------------------------------------------- | ------------------------------- | --------- | --------------------------------------- |
| `--paper`                                      | `#eeece1`                       | `#171c20` | page background                         |
| `--paper-raised`, `--paper-sunk`               | `#f7f5ee`, `#e4e1d3`            | dark pair | code blocks, inline code                |
| `--ink`, `--ink-2`, `--ink-3`                  | `#18212b`, `#47525f`, `#616b77` | light set | text, secondary text, captions          |
| `--rule`, `--rule-strong`                      | `#d0ccbc`, `#a9a696`            |           | hairlines; section rules                |
| `--inst-bg`                                    | `#0e1519`                       | `#0d1215` | instrument screen                       |
| `--inst-panel`, `--inst-raised`, `--inst-edge` |                                 |           | instrument faceplate, controls, borders |
| `--inst-ink`, `--inst-ink-2`, `--inst-ink-3`   |                                 |           | text inside an instrument               |

Components never use these directly. They use the **contextual aliases**, which resolve to the
paper values on the page and to the instrument values inside `.instrument`:

`--surface`, `--surface-raised`, `--surface-sunk`, `--text`, `--text-2`, `--text-3`, `--line`,
`--line-strong`, `--grid`, `--grid-strong`.

That is why the same `Heatmap` or `LineChart` works inside a `Piece` and inside a `Figure` on paper.

### The data palette

One color per kind of thing, used with the same meaning in every piece, figure and inline
highlight of the course. After two lessons a learner reads the colors without a legend.

| Token           | Kind                                     | On an instrument     | As ink on light paper |
| --------------- | ---------------------------------------- | -------------------- | --------------------- |
| `--c-token`     | text, tokens, raw input                  | `#d1a741` amber      | `#8a5a00`             |
| `--c-vector`    | embeddings, activations, hidden states   | `#6de5f6` cyan       | `#00708a`             |
| `--c-attention` | attention, connections, retrieval links  | `#c754a7` magenta    | `#a62d88`             |
| `--c-param`     | weights, parameters                      | `#4f82f9` blue       | `#2f5fd6`             |
| `--c-grad`      | loss, error, gradients                   | `#e25a2d` red-orange | `#bb3006`             |
| `--c-prob`      | probabilities, outputs, predictions      | `#5bf47b` green      | `#246f3b`             |
| `--c-tool`      | tools, external systems, agents' actions | `#c19fe9` violet     | `#7334cf`             |

Helpers, not kinds: `--c-neutral` for context marks that carry no category, and `--c-neg` /
`--c-pos` (blue and red-orange) for the **sign** of a value on a diverging scale.

How to choose: ask what the mark _is_, not which series it is. Data points fed to a model are
`token`. What a model predicts is `prob`. An error bar, a residual or a loss curve is `grad`. A
knob the training turns is `param`. The reference lesson uses four of them this way.

Rules:

- **Tokens only.** No hex, `rgb()`, `hsl()` or named colors in a component; the lesson doctor
  rejects them (rule `raw-color`). In TypeScript use `kindVar(kind)`, `kindMix(kind, strength)`
  (a sequential ramp: one hue mixed toward the surface) and `signMix(value)` (diverging) from
  `@kit`. In Canvas 2D code read the values with `kindColor(canvas, kind)` and
  `readToken(canvas, '--grid')` from `@kit`, and redraw on `onThemeChange`.
- **A color means its kind, never "series 3".** Two lines of the same kind are told apart by a
  dashed stroke, direct labels or `--c-neutral` for the ones that are only context.
- **Identity never rests on color alone.** Label marks directly or add a `Legend`. Text stays in
  the text tokens; a swatch or mark beside it carries the color.
- **In prose**, the first mention of a kind of thing may take its ink with the classes `k-token`,
  `k-vector`, `k-attention`, `k-param`, `k-grad`, `k-prob`, `k-tool`. Use it once, not on every
  occurrence.

Validation, run with the `dataviz` skill's palette validator on the instrument surface
(`#0e1519`), all 21 pairs: the worst pair under simulated protanopia or deuteranopia has ΔE 9.2
(target 8 or more), and every color has at least 4.6:1 contrast against the surface. The seven
colors sit above the validator's default lightness band on purpose: they are luminous marks on a
dark screen. On light paper the hues are used for words only, where blue and violet are close for
some readers, which is one more reason they always label a word and are never the only signal.

## Type

| Role                                  | Family                     | Token            |
| ------------------------------------- | -------------------------- | ---------------- |
| Headings                              | Fraunces (variable)        | `--font-display` |
| Body                                  | Atkinson Hyperlegible Next | `--font-body`    |
| Code, and everything in an instrument | JetBrains Mono             | `--font-mono`    |

Fonts are self-hosted through Fontsource; nothing loads from another host.

Sizes are tokens: `--fs-00` 13px and `--fs-0` 14px (labels inside instruments), `--fs-1` 15px
(captions, meta), `--fs-2` 18px (body), `--fs-3` 21px (lead), `--fs-4` 24px, `--fs-5` 32px,
`--fs-6` (page title), `--fs-7` (landing display). Body line height is 1.62.

- Sentence case everywhere. No all-caps labels, no letter-spaced eyebrows above headings.
- Inside an instrument: labels and numbers are mono with `font-variant-numeric: tabular-nums`;
  sentences (the "try this" prompt, scene captions) are body type.
- Numbers go through `@core/format` (`fmt`, `fmtSigned`, `fmtPct`, `fmtCount`, `fmtAuto`), which
  also prints a real minus sign.
- Text inside a drawing is never smaller than 11px and does not scale with the drawing: measure
  the container and lay out in pixels.

## Layout

- Reading column: `--w-text` (41rem, about 68 characters). Pieces may break out to `--w-piece`
  (1100px). Page frame: `--w-page`.
- Space comes from the 4px scale `--sp-1` to `--sp-9`.
- Shape: `--r-inst` 18px for the instrument and nothing else; `--r-ctl` 6px for controls inside
  it; `--r-chip` 4px for chips, cells and code; `--r-page` 2px for things printed on paper.
- Every piece works at 360px wide with no horizontal scrolling of the page. On phones an
  instrument goes full-bleed and its panels stack. `pnpm verify` fails a page that overflows.
- **Code never scrolls.** A long line gets more room first: a block in the reading column grows to
  the right, and beside text it takes the larger column or goes under the text. What still does not
  fit wraps, continuing under its own indentation (`web/src/lib/code-lines.ts`).
- A lesson page is `.prose`: text blocks are held to the reading column, islands size themselves.
  A section heading (`h2`) is large and has space above it, no rule.

## Anatomy of an instrument

`Piece` draws the frame. Every interactive piece of the course uses it, so all of these come for
free and look the same everywhere:

```
┌──────────────────────────────────────────────────────────┐
│ Gradient descent finds the line              ● real data │  title, data badge
│                                                          │
│ Press play, then raise the learning rate…                │  one instruction, visible result
│                                                          │
│                                                          │
│                      the screen                          │  your picture (often a Scene)
│                                                          │
│ caption for the current step                             │
│ ▶  ⏮ ⏭  ────────●──────────────────────  step 12/40  1× │  Scene transport
│                                                          │
│ w 0.74    b 0.53    loss 0.072     ● data ─ prediction   │  readouts and legend
│                                                          │
│ Learning rate ──────●────   ◐ Show errors   [New data]   │  controls
│                                                          │
│ <> gradient_descent.py                           ↺ Reset │  code behind it, reset
└──────────────────────────────────────────────────────────┘
```

Every piece has: a **title**; a one-line **"try this"** prompt that names one action with a
visible result; keyboard-reachable **controls**; a **reset**; a badge that says **real data**
(numbers come from code in this repo), **scripted model** (the code really ran, but a hand-written
stand-in plays the language model, so nothing measures a model) or **illustrative** (hand-made for
clarity); and a **link to the code** that produced what is shown.

## The opened model

One picture stands for the whole course: a language model opened into seven plates, one for each
data color (tokens, vectors, attention, weights, probabilities, loss, tools).

- **On the landing page** it is a Three.js scene (`components/landing/OpenModel.svelte`, drawn by
  `opened-scene.ts`). It opens once by itself, then only moves when the reader turns it, picks a
  plate or sends the sentence through. Each plate turns on its own axis, so the row never leaves its
  place. Each drawing has one bright part and the rest is quiet; the first three follow the token
  "it" along the same line. When the sentence goes through, one plate at a time lights up and a
  line of text says what happens there: nothing is drawn between the plates.
- The first four plates and the probabilities show exported GPT-2 numbers. The loss map belongs to
  the linear regression lesson, and the page says so. The tools plate is a drawing.
- **In every lesson header** it is a small flat drawing (`OpenModelFlat.astro`) with the plates the
  lesson is about lit. `web/src/data/lit.ts` says which ones; a new lesson needs its line there.
- Without WebGL, without JavaScript or before the scene loads, the flat drawing takes its place.

## The kit

Import from `@kit` in Svelte files and from `@kit/prose` in MDX. Each source file starts with a
usage example and documents every prop; the gallery shows them live.

| Group          | Components                                                                                                                    |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Frame and time | `Piece`, `Scene`, `Step`, `Scrolly`, class `Timeline`, helper `phase`                                                         |
| Data views     | `Heatmap`, `TokenStrip`, `BarList`, `LineChart`, `Scatter`, `NetworkDiagram`, `FlowDiagram`, `Axes`, `Tooltip`                |
| Controls       | `Slider`, `Toggle`, `Segmented`, `Button`, `Readout`, `Legend`                                                                |
| Prose (MDX)    | `Callout`, `Term`, `Figure`, `Exercise`, `CodeFromRepo`                                                                       |
| Exercises      | `Quiz`, `Predict`, `OrderSteps`, `FillCode`, `WriteCode` (islands: `client:visible`), `Goal` (inside a `Piece`), `ModuleTest` |
| Helpers        | `ElementSize`, `kindVar`, `kindMix`, `signMix`, `readToken`, `kindColor`, `onThemeChange`, `registerPiece`                    |

Which view for which job:

| You are showing                                      | Use                                           |
| ---------------------------------------------------- | --------------------------------------------- |
| A matrix: attention, weights, similarities, Q-values | `Heatmap` (`diverging` for signed values)     |
| A sequence of tokens, with or without a weight each  | `TokenStrip`                                  |
| A ranking or a distribution over a few named things  | `BarList` (`max={1}` for probabilities)       |
| A quantity over steps or time                        | `LineChart` (`cursor` shows "now" in a scene) |
| Points in a plane: an embedding map, a dataset       | `Scatter` (canvas, pan, zoom)                 |
| A layered network with values flowing through it     | `NetworkDiagram` (`flow` animates a pass)     |
| A pipeline, a loop or a protocol with messages       | `FlowDiagram` (`messages` and `t`)            |
| One number that matters                              | `Readout`                                     |

If nothing fits, draw your own SVG inside a `Piece` with the same tokens and mark specs, as the
reference lesson does for its loss map, and list it under "Kit candidates" in your status file.

### Mark specs

- Lines 2px. Markers at least 8px across, with a 2px `--surface` ring when they can overlap.
- A 2px gap between fills that touch. Bar ends rounded 3 to 4px, anchored at the baseline.
- Grid and axes are recessive: `--grid` for grid lines, `--grid-strong` for the zero line,
  `--text-3` for tick labels. One y axis per chart, never two scales.
- Sequential data: one hue, more ink for more value (`kindMix`). Diverging data: `--c-neg` and
  `--c-pos` with the surface as the neutral midpoint (`signMix`). Never a rainbow.
- Every data view has a hover layer: a tooltip on the mark under the pointer, or a crosshair
  with a tooltip on lines. Hit targets are larger than the marks.
- Cartesian views draw their own grid: put them in `<Piece grid={false}>`.

## Time, motion and capture

A star piece is a **scene**: its picture is a pure function of a `Timeline` value (`t`, `step`,
`stepT`). Nothing that affects the picture may use `Date.now()`, timers or `Math.random()`
(use `createRng` from `@core/rng`). In return you get, from one code path:

- play, pause, step, scrub and speed in the transport bar;
- the keyboard: Space plays and pauses, ← and → step, Home and End jump;
- reduced motion: with `prefers-reduced-motion` nothing autoplays and stepping jumps;
- capture: `pnpm capture <lessonId>` seeks the scene frame by frame and writes an MP4, a GIF
  under 4 MB and a poster PNG to `web/public/media/<lessonId>/`. The contract is in
  [`web/src/kit/capture.ts`](../web/src/kit/capture.ts): a `Scene` inside a `Piece` registers
  itself; `?capture=<pieceId>` shows that piece alone at 1280×720 without controls.

Use motion for a change of state the learner should follow: a ball taking a step, a message
crossing an arrow, bars reshaping. Do not animate entrances, do not add hover flourishes, and
never loop an animation that nobody started. CSS transitions are for hover and focus feedback;
a transition on a data mark must be off under `html.is-capture`.

Keep a scene at 8 seconds or less at normal speed where you can, so the GIF needs no speed-up.

## Accessibility

- Every control is reachable with Tab and operable from the keyboard, with a visible focus ring
  (`outline: var(--focus)`).
- SVG and canvas views have `role="img"` (or `role="group"` when parts are interactive) and an
  `aria-label` that says what is shown, including the current values when they are few.
- Meaning never depends on color alone, on hover alone, or on motion alone.
- Text contrast: ink on paper and light on instrument are both above 7:1 for body text.
- `pnpm verify` loads each page at desktop, 360px mobile and dark theme, and fails on console
  errors, islands that did not hydrate, horizontal overflow, images without alt text and dead
  internal links. Its screenshots land in `web/.verify/<lessonId>/`: open them and look.

## Names and handles

- **A name is not a word.** In a prompt, put the name of something the learner handles between
  backticks: ``Drag the tip of arrow `a` …``. It becomes a tag, and `names` on `Piece` gives it the
  color it has in the drawing. A `Slider` label takes backticks too, so both show the same tag.
- **What can be dragged looks draggable before anyone touches it.** Draw a `Grip` on it: arrowheads
  for the ways it moves, and a ring that spreads three times when it comes into view.

## Checklist for a piece

1. It sits in a `Piece` with `id`, `title`, `prompt`, `data`, `source` and `onreset`.
2. The first thing the learner can do is obvious, and doing it changes something visible.
3. Colors are tokens, each used for its kind; a legend or direct labels name them.
4. It reads well at 360px, at 1100px and in the dark theme. You looked at the screenshots.
5. If it moves, the motion is driven by a `Timeline`, and it can be stepped.
6. Numbers shown are computed by code in the repo, and the badge says so honestly.
7. Tab reaches every control; the focus ring is visible.

## What we do not do

- Rounded cards with drop shadows, gradient washes, glass effects.
- All-caps labels, letter-spaced eyebrows, emoji as icons, arrows appended to link text.
- A hue used as an accent or to make something "pop".
- Decorative animation, parallax, entrance effects on scroll. The one exception: a diagram on paper
  may draw itself once, in reading order, when first seen (`docs/PATTERNS.md`). Text never animates.
- Charts with two y axes, rainbow color scales, a number printed on every point.
- UI libraries and utility-class frameworks: plain CSS with these tokens, so the look is ours.
