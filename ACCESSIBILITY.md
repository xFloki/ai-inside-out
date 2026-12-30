# Accessibility

We want people to be able to learn from this course whatever way they use a computer. Our target for
the site is [WCAG 2.2](https://www.w3.org/TR/WCAG22/), level AA. **We cannot say yet that the site meets it**,
and this page says what we checked, what we have not and how to tell us about a barrier.

## What the site is built to do

These are the rules for every page, from [docs/DESIGN.md](docs/DESIGN.md). A page that breaks one has
a bug.

- Every control can be reached and used with the keyboard, with a visible focus ring.
- Drawings have a text alternative that says what they show.
- Nothing depends on color alone, on hover alone or on motion alone.
- With reduced motion turned on in your system, nothing plays by itself, and animations can be
  stepped through.
- Pages work from 360 pixels wide, in a light and a dark theme.

## What we checked

- **On every change**, `pnpm check` opens the lesson pages in headless Chrome at desktop size, at 360
  pixels wide and in the dark theme. It fails on images without alt text, content wider than the
  screen, dead internal links and pieces that do not load.
- **On December 30, 2026**, we ran [axe-core](https://github.com/dequelabs/axe-core) 4.14.1 with its
  WCAG 2.0, 2.1 and 2.2 A and AA rules on all 143 pages of the site, in Chrome 159 at 1280 pixels
  wide, in both themes, with reduced motion on. The first run found low contrast, small targets and
  missing labels. We fixed them and tested again until none were left. Each page was tested as it loads,
  without using its controls. This run is not part of `pnpm check`, so a later change can break it.

Automatic tools find only some of the barriers. **Nobody has tested the course with a screen reader**,
with voice control or with other assistive technology, and no person with a disability has reviewed it
for us.

## Known limitations

- What appears only after you use a control was not covered by the axe-core run, and neither were
  narrow screens. axe-core also marks things it cannot decide by itself, such as text over a drawing,
  and nobody has gone through that list.
- The animations in the README files are GIFs, which cannot be paused from the page. The site has the
  same pieces with play, pause and step controls.
- Other browsers, zoom and text resizing have not been tested.

## Report a barrier

Open an [accessibility issue](https://github.com/xFloki/ai-inside-out/issues/new?template=accessibility.yml).
Say which page it is and what you could not do. Your browser and any assistive technology help us
reproduce it, but you do not have to share them, or anything about yourself. If a lesson is blocked
for you, say so, and we will look for another way to give you that content.

This is a small open-source project and we cannot promise dates.
