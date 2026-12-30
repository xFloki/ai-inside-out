# Rune spells lab: status

Branch: `claude/project-thread-sw3o1j` · Updated: 2026-12-30 (asked for by alejandro)

`/build/rune-spells/`, "Draw a rune, cast a spell": a neural network from nothing in five steps
(neuron, loss, backpropagation, training, data augmentation). **Not to be merged until alejandro has
tried it.**

## Decisions taken without asking

- The game works before any code, with a ready-made network, and a label always says who reads.
- Drawings are read where they are on the glass, without centering them first. That is what makes the
  network of step 4 fail on small runes in a corner, and step 5 fix it.
- First idea, checked: "more drawings help". With fifteen of each rune instead of five, all large and
  centered, the made-up hands stayed at 65 of 100. The page says so.
- Freezing the hidden layer still learns the page completely, and reads 56 of 100 hurried drawings
  against 65. The page says this too, so that backpropagation is not oversold.

- After alejandro's first try (30 Dec, 21:24 Madrid): the foes are four goblins, drawing and casting are
  two separate moments, and every spell travels and stops its goblin in its own way. The five steps
  and the Python did not change. A drawn rune waits until you cast it (button, tap or space bar), so
  you see what the network read before you spend the spell, and can draw again.
- Lightning lights the corridor once and dims, and the skeleton shows twice in about a second, to
  stay clear of flicker. With reduced motion there is no shaking and only one skeleton.

## Shared files touched (and why)

- `web/src/build/python/harness.py`, `python.ts`: `fast` in a `draw` request, because counting lines
  made training take about half a minute.
- `web/src/build/list.ts`: the entry for the landing page.

## Known gaps

- Every percentage comes from simulated hands. No person has drawn on it yet.
- Not in the roadmap yet, and no lesson links to it.
