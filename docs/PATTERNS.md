# Paper patterns

How a lesson page gets its rhythm between the pieces. [DESIGN.md](DESIGN.md) describes the visual
system and the instruments; this file describes the page around them. The components live in
`web/src/kit/prose/`, the live gallery is `/kit/patterns/` on the site, and the research behind
the rules is in [research/visual-teaching.md](research/visual-teaching.md).

A lesson that follows the anatomy (hook, idea, intuition, inside, code, pitfalls, check, deeper)
can still be a long column of text with three pieces in it. That is what these patterns fix.

## Five rules

1. **Two screens, one picture.** A reader never scrolls more than about two screens of prose
   without something to look at. Small things count: a `Formula`, a `Pipeline`, a `Sketch`.
2. **Words beside the picture.** When a paragraph is about something visible, the two sit side by
   side (`Spread`, the `visual` slot of a `WalkStep`), not one above the other.
3. **Steps are steps.** Anything that happens in an order is a `Walkthrough` or a `Scene`, never
   paragraphs that begin with a bold number.
4. **One color code, in the math too.** A symbol that stands for a kind of thing wears that
   kind's color in the formula (`Formula`), as it does in the piece and in the prose.
5. **Nothing moves without a reason.** A diagram may draw itself once, in reading order, when the
   reader first reaches it. Text and layout never animate in. Nothing loops by itself.

## Which pattern for which job

| You have                                                   | Use                                    |
| ---------------------------------------------------------- | -------------------------------------- |
| The one sentence of the lesson                             | `KeyIdea`, with a small visual         |
| The formula a section is about                             | `Formula`, symbols colored by kind     |
| A paragraph that talks about a piece, a figure or a table  | `Spread`                               |
| A mechanism with an order: a training step, a pipeline     | `Walkthrough` and `WalkStep`           |
| A flow or a loop to show at a glance                       | `Pipeline` (static, on paper)          |
| A flow the learner plays, with messages moving             | `FlowDiagram` in a `Piece` (from @kit) |
| Several parallel items: pitfalls, variants, tools          | `Tiles` and `Tile`, each with a sketch |
| The same thing done several ways                           | `Tabs` and `Tab`                       |
| Two to four numbers that frame the lesson                  | `Stats` and `Stat`                     |
| A shape or an idea that needs a drawing, not data          | `Sketch`                               |
| What the reader can do at the end                          | `Recap`                                |
| A question, a prediction, steps to order, code to complete | the exercise components (block FW)     |

```mdx
import {
  Spread,
  Walkthrough,
  WalkStep,
  KeyIdea,
  Tiles,
  Tile,
  Tabs,
  Tab,
  Formula,
  Pipeline,
  Sketch,
  Stats,
  Stat,
  Recap,
} from '@kit/prose';
```

Every component documents its props and shows an example at the top of its file.

Write markdown inside a component (lists, tables, several paragraphs) without indentation and
with a blank line before and after it. Prettier joins an indented list into one line.

Inside a `WalkStep`, `Spread` or `Tile`, write the text first and the `visual` slot last. Text after
the slot has broken a drawing.

## The shape of a lesson page

The anatomy headings stay as they are (the lesson doctor checks them). What changes is what goes
under each one. The reference lesson, `m01_learning_from_data/l01_linear_regression`, is the
worked example.

| Section                  | Before                         | Now                                                                                                   |
| ------------------------ | ------------------------------ | ----------------------------------------------------------------------------------------------------- |
| Hook                     | question, star piece           | The same. The lesson header already says what is inside.                                              |
| The idea in one sentence | a paragraph                    | `KeyIdea`: the sentence as a poster, kinds colored, with a `Pipeline` or `Formula` beside it.         |
| Intuition                | paragraphs, a table, a piece   | A `Spread`: the small-number example on one side, its table or piece on the other.                    |
| Inside                   | bold-numbered paragraphs, math | A `Walkthrough`. Each `WalkStep` pairs the words with its `Formula` and the code region that does it. |
| Code                     | listings one under the other   | The loop that ties the steps together, then `Tabs` for "from scratch" and each real library.          |
| Pitfalls                 | a bullet list                  | `Tiles` with `mark="pitfall"`, each with a `Sketch` that shows the mistake.                           |
| Check yourself           | quizzes                        | A `Recap` first, then `Quiz`, `Predict`, `OrderSteps`, `FillCode`, `Exercise`.                        |
| Go deeper                | a list                         | The same.                                                                                             |

Word count stays 900 to 1,800. The patterns do not add text; they move the text next to what it
explains.

## Formulas

`Formula` renders with KaTeX when the site is built. Wrap a symbol in `\k<kind>{…}` to color it:
`\ktoken`, `\kvector`, `\kattention`, `\kparam`, `\kgrad`, `\kprob`, `\ktool`. Choose the kind
by what the symbol is ([DESIGN.md](DESIGN.md), "The data palette"), and name each colored kind in
the `legend`. An entry without a `kind` stays in ink. Write the TeX in a raw string so backslashes survive:

```mdx
<Formula
  size="large"
  tex={String.raw`\kprob{\hat{y}} = \kparam{w}\,\ktoken{x} + \kparam{b}`}
  legend={[
    { kind: 'prob', symbol: String.raw`\hat{y}`, text: 'the prediction' },
    { kind: 'param', symbol: 'w, b', text: 'the knobs the program turns' },
    { kind: 'token', symbol: 'x', text: 'the input' },
  ]}
/>
```

Use it for the one or two formulas a section is about. Supporting math stays in `$…$` and `$$…$$`.

## Sketches

A `Sketch` is an inline SVG that uses classes instead of styles, so it follows the theme and the
palette by itself:

| Class                             | Draws                                            |
| --------------------------------- | ------------------------------------------------ |
| `ink`, `ink-2`, `ink-3`           | a stroke in the text colors                      |
| `hair`                            | a thin rule: an axis, a baseline                 |
| `s-<kind>`                        | a stroke in a data color (`s-prob`, `s-grad`, …) |
| `f-<kind>`, `t-<kind>`            | a fill in a data color; a pale tint of it        |
| `fill-ink`, `fill-paper`          | a fill in ink; a fill in the page color          |
| `thin`, `dashed`                  | modifiers for a stroke                           |
| `<text>`, `<text class="strong">` | small mono labels                                |

- Draw at the size it will be shown: a `viewBox` about 320 wide for a tile or a column, about
  640 for the reading column. Text is 12px and must stay readable.
- Make parts draw in order with `data-draw="stroke"` (add `pathLength="1"`), `data-draw="fade"`
  or `data-draw="rise"`, and `style="--i: n"` for the order. Lead the eye the way you would
  point at the picture while explaining it.
- A sketch shows a shape or an idea and its numbers are hand-made. A result belongs in a piece
  with exported data and the "real data" badge.
- Give every sketch an `alt` that says what it shows.
- Straight quotes in a label become curly ones. Write code as a string expression:
  `<text …>{'"model": …'}</text>`.

## Motion on paper

The site's rule is that motion explains a change of state or it is removed. On paper there is
exactly one kind of motion: a diagram that draws itself once, in reading order, the first time
it scrolls into view (`DrawOnce`, used by `Pipeline`, `Sketch` and `Walkthrough`). It is the
equivalent of a teacher building a drawing on the board, and it follows the signaling principle:
it tells the reader where to look first.

- It runs once. Scrolling back does not replay it.
- With reduced motion, without JavaScript, in capture mode and in automated browsers, nothing is
  hidden and nothing moves. Add `?draw=1` to a URL to watch the motion in an automated browser.
- Paragraphs, headings, tiles and whole sections never fade or slide in.
- The reading progress line at the top of a lesson and the section rail at its right edge follow
  the scroll position; they are navigation, not decoration.

## What the lesson shell does for you

`web/src/layouts/Lesson.astro` adds, with no work from the lesson:

- a header with the module's lessons as a strip (read, here, to come), the title set large, and
  what is inside the lesson, counted from the MDX: pieces, code listings, questions;
- a reading progress line along the top of the window;
- a section rail at the right edge from 1024px up: a tick per section, names on hover, the
  current one marked;
- section rules that run the width of a piece;
- a "Next" link with the next lesson's summary.

## Checklist for a page

1. Under "The idea in one sentence" there is a `KeyIdea`, and each kind it names is colored once.
2. "Inside" is a `Walkthrough` (or a `Scene`), and every step has something to look at.
3. No more than about two screens of plain prose anywhere. You checked on the 1280px screenshot.
4. The main formula is a `Formula` with a legend.
5. Pitfalls are `Tiles` with sketches, not a bullet list.
6. It reads well at 360px and in the dark theme. You looked at the screenshots.
