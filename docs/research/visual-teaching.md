# How the best visual teaching is done, and what we take from it

Research notes behind [PATTERNS.md](../PATTERNS.md). Written on 29 December 2026 by block FV after
The project owner asked for lessons with "life, modernity and movement" instead of a long column of
markdown. Each finding ends with what it changes on this site.

## What the evidence says

Richard Mayer's summary of the multimedia learning experiments (_Research-Based Principles for
Designing Multimedia Instruction_, 2014) gives median effect sizes per principle. The ones that
apply to a web lesson:

| Principle           | What it says                                               | Median effect | Tests    |
| ------------------- | ---------------------------------------------------------- | ------------- | -------- |
| Multimedia          | Words and pictures teach better than words alone           | 1.35          | 13       |
| Coherence           | Leave out material that does not serve the idea            | 0.86          | 18 of 19 |
| Spatial contiguity  | Put the words next to the part of the picture they explain | 0.82          | 9 of 9   |
| Pre-training        | Name the parts before explaining how they work together    | 0.78          | 10 of 10 |
| Generative activity | Ask the learner to produce something                       | 0.71          | 37 of 44 |
| Signaling           | Highlight what matters, in the order it matters            | 0.70          | 26 of 28 |
| Segmenting          | Break the lesson into learner-paced parts                  | 0.67          | 7 of 7   |

Three more results shape the patterns:

- **Predict first.** Readers who commit to a prediction before seeing the answer recall it better
  (Kim et al., reported in Hohman et al., _Communicating with Interactive Articles_, Distill,
  2020). Trying a problem before the explanation helps conceptual understanding and transfer:
  Cohen's d = 0.36 over 166 comparisons, up to 0.58 when the design is followed closely (Sinha
  and Kapur, _Review of Educational Research_, 2021).
- **Steppers match or beat scrollytelling.** In the studies the Distill paper reviews, readers
  preferred stepped or scrolled stories to static ones, but comprehension was better with
  slideshow-like steps than with one long scroll (McKenna et al., 2017; Zhi et al., 2019). Both
  were measured on desktop.
- **Many readers never touch an interactive.** The Distill paper reports this as a newsroom rule
  of thumb and adds that readers do interact when the interaction is the point. So a piece must
  show something true before anyone touches it, and the first action must be obvious.

## What the best work does

| Work                                                       | What to steal                                                                                                                                                 |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Bartosz Ciechanowski's essays (ciechanow.ski)              | A figure every few paragraphs, each with one slider and one idea. Text refers to the figure directly above it. No chrome between reader and object.           |
| Distill (distill.pub)                                      | Diagrams in the margin and breaking out of the column, colored terms that match colored marks, details on demand.                                             |
| Transformer Explainer (Cho et al., 2024, arXiv:2408.04619) | Overview first with data flowing left to right; detail collapsed until asked for; one visual language repeated so that patterns are recognized; a live model. |
| 3Blue1Brown                                                | Color-coded math: a symbol keeps its color in the formula, the picture and the narration. Pictures are built up one part at a time.                           |
| Brilliant (brilliant.org, "How Brilliant teaches math")    | A question before the procedure, a concrete picture before notation, one manageable idea per section, feedback while the reasoning is fresh.                  |
| Sam Rose (samwho.dev) and Josh Comeau (joshwcomeau.com)    | Small playable widgets inline with the text, a warm voice, a recap of what just happened after every interaction.                                             |
| The Pudding, NYT graphics                                  | Strong openings: the first screen is the picture, not the introduction. Big numbers as typography.                                                            |
| Red Blob Games (redblobgames.com)                          | The same diagram repeated with one thing changed, so differences read at a glance.                                                                            |

## What was wrong with our reference lesson

Measured on the 1280 px screenshot of `m01_learning_from_data/l01_linear_regression` before this
work: the page is 11,460 px tall; the three pieces take about 2,600 px of it. The other three
quarters are a single 41rem column, so on a laptop more than half of the width is empty for most
of the scroll. The mechanism ("Inside") is four paragraphs that each contain a formula, far from
the code that implements it. Pitfalls are a bullet list. Nothing tells the reader where they are
in the lesson, and nothing moves unless they press play.

## What we do about it

1. **Never more than about two screens of prose without a picture** (multimedia). Small drawings
   count: a `Formula` with colored terms, a `Pipeline`, a `Sketch`.
2. **Words beside the picture, not above it** (spatial contiguity). `Spread` puts text and a
   visual side by side at piece width; `Walkthrough` pairs each step with its formula, its code
   and its picture.
3. **One color per kind of thing, in the math too** (signaling). `Formula` colors each symbol
   with the data palette and names it in a legend, so the formula, the piece and the prose share
   one code.
4. **Mechanisms are steps, not paragraphs** (segmenting, and steppers over long scrolls).
   `Walkthrough` numbers them; a `Scene` plays them.
5. **Name the parts first** (pre-training). `KeyIdea` states the idea as a poster with its parts
   drawn, before the lesson explains any of them.
6. **Diagrams draw themselves once, in reading order** (signaling). This is the only motion on
   paper: it shows the order in which to read a picture. Text and layout never animate.
7. **The reader always knows where they are** (segmenting). The lesson shell shows a progress
   line with the sections, and a header that says what is inside the lesson.
8. **Ask before telling** (generative activity). The exercise components `Predict`, `OrderSteps`,
   `FillCode` and `Goal` (block FW) carry this; the patterns leave room for them.
9. **Leave things out** (coherence). No decoration that does not teach: no stock illustrations,
   no parallax, no looping background motion. The life comes from the subject.

## Platform notes

- CSS scroll-driven animations (`animation-timeline: scroll()` and `view()`) are Baseline "newly
  available" since Firefox 159 shipped them on 27 October 2026; Chrome has had them since 115 and
  Safari since 26. We use them only as an enhancement (`@supports`), with a static fallback.
- Everything in `@kit/prose` renders at build time. The patterns add one small inline script
  (drawing diagrams when they scroll into view, tabs) and no dependencies.
