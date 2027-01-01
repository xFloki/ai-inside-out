---
name: build-lesson
description: Build one lesson of the AI Inside Out course end to end (Python, data export, interactive piece, page, README, checks, review). Use when asked to build, write, finish or continue a lesson, or a block of lessons.
---

# Build a lesson

One lesson, from an id in `curriculum.json` to the definition of done. Work through the steps in
order; each step ends with something you can check. The golden example of every file is the
reference lesson, `m01_learning_from_data/l01_linear_regression`. When this file and the
reference lesson disagree about a detail, copy the reference lesson.

Read first, once per session: `AGENTS.md`, `docs/CONVENTIONS.md`, `docs/WRITING.md`,
`lessons/AGENTS.md`, and before any web work `docs/DESIGN.md` and `web/AGENTS.md`.

## 0. Start clean

```bash
git fetch origin main && git switch -c feat/<name> origin/main   # a new branch, named after the work
pnpm run setup                                                   # once per checkout
pnpm new:lesson --list Bxx                                       # your lessons
```

Create `docs/status/<block>.md` from the template in `docs/status/README.md` if it does not exist.

## 1. Design the lesson before writing any of it (10 minutes)

Read the lesson's entry in `docs/PLAN.md` section 7 (U: what the learner understands, C: the code,
P: the piece), the lessons listed as its prerequisites, and the lessons next to it, so you neither
repeat nor skip. Then write these lines in your status file:

- **The idea in one sentence.** If you need two sentences, the lesson is two lessons: narrow it.
- **The hook question**, which the page answers by the end.
- **The piece.** What the learner changes, what they see change, and the "try this" instruction.
  It must show the mechanism itself. If removing the piece would not hurt the explanation, it is
  decoration: design another.
- **The data the piece needs**, as a sketch of the JSON (names, shapes, how many steps).
- **The small example** used in "Intuition", with real numbers you will compute in step 3.

## 2. Scaffold

```bash
pnpm new:lesson <lessonId>
```

It creates every file from templates and never overwrites. Every placeholder is marked
`TODO(scaffold)`; the lesson cannot be marked ready while one remains.

## 3. Python: implementation, tests, export

Rules are in `lessons/AGENTS.md`. In short:

1. Write the from-scratch implementation: NumPy first, PyTorch when autograd or a real model is
   needed. Standard names, shape comments, short functions in the order the page explains them.
   Mark what the page will show with `# region: name` / `# endregion`.
2. Write tests a learner could verify: a hand-computed value, a shape, a loss that goes down,
   agreement with the library version. Offline, under 60 s for the lesson.
3. Write `export.py`: seeded, deterministic, through `lessons.common.export`. Export what the
   piece needs and nothing else: small arrays, a few hundred steps at most, rounded floats.
4. Run it and commit the output:

```bash
uv run python -m lessons.<module>.<lesson>.export
pnpm check:lesson <lessonId> --fast
```

Compute the numbers for the "Intuition" example now and keep them; the page must match the code.

If the web kit is not on `main` yet, stop here, commit, push, and start step 3 of your next
lesson. Come back when `docs/DESIGN.md` and the reference lesson exist.

## 4. The piece

Lives in `web/src/lessons/<lessonId>/`. Rules are in `web/AGENTS.md` and `docs/DESIGN.md`.

- Build it from the kit: `import { Piece, Scene, Step, Slider, LineChart, … } from '@kit'`. The
  gallery at `/kit/` shows every component with its props; the rules for writing a component are
  in `web/src/kit/README.md`. If the kit lacks something, build it in your lesson folder and list
  it under "Kit candidates" in your status file.
- Load data with `loadData` / `loadTensors` from `@core/data`. Never fetch a hard-coded path.
- **A scene is a function of time or step**, never of timers: it can be paused, stepped, scrubbed
  and captured frame by frame.
- **Tokens only.** Colors come from the design tokens, and each data color means one kind of thing
  across the whole course (tokens, vectors, attention, parameters, gradients, probabilities, tools).
- Every piece has a title, a one-line "try this", keyboard-reachable controls, a reset, a
  "real data" or "illustrative" badge, and a link to the code that produced its data.
- It works at 360 px wide, in the dark theme, and with reduced motion (still steppable).
- Logic that can be tested without a browser goes in a `.ts` file next to the component, with a
  Vitest test.

## 5. The page

`web/src/content/lessons/<lessonId>.mdx`. Follow `docs/WRITING.md`: the anatomy and section
lengths, the voice, the terminology and notation tables.

- The page is not a column of text. Follow `docs/PATTERNS.md`: `KeyIdea`, `Walkthrough`, `Formula`,
  `Pipeline`, `Tiles`, `Recap` (gallery at `/kit/patterns/`). A process with more than two steps
  gets a diagram.
- Links to other lessons: `<LessonLink id="…" />` from `@kit/prose`.
- The hook is one question and the piece, before the first heading.
- Code comes from the repo through `CodeFromRepo` (`file=` and `region=`), never pasted. Prose
  components (`Callout`, `Term`, `Figure`, `Exercise`, `CodeFromRepo`) come from `@kit/prose`;
  terms link to the glossary in `web/src/data/glossary.ts`.
- Each formula is followed by what it does in plain words and by the same computation on the
  small example.
- Three to five "Check yourself" items; at least one needs the piece to answer, and at least one is
  hands-on (`Predict`, `OrderSteps`, `FillCode`, or `Goal` in a piece; examples in `/kit/`).
- Two or three questions for the module test in `web/src/lessons/<lessonId>/questions.ts`.
- Check every explanation, not only every number: see "Learned the hard way" in `AGENTS.md`.
- "Go deeper": sources you have opened and verified. Current facts are searched and dated.
- Keep `status: draft` until step 8 passes.

## 6. The lesson README

`lessons/<lessonId>/README.md`: the GitHub face of the lesson (anatomy in `docs/WRITING.md`).
Paste the real output of the demo. It is a technical summary, not a copy of the page.

## 7. The gate

```bash
pnpm check:lesson <lessonId> --block Bxx
```

Fix and repeat until it passes with nothing skipped. The doctor says how to fix each finding.
**Never weaken a gate**: no skipped test, no loosened rule, no raised budget. If the same check
still fails after five rounds, write it under "Known gaps" in your status file and move on.

## 8. Look at it

`pnpm verify <lessonId>` (part of the gate) writes screenshots to `web/.verify/<lessonId>/`:
`desktop.png`, `mobile.png` (360 px) and `dark.png` for the whole page, and
`piece-<id>-desktop.png` / `piece-<id>-mobile.png` for each piece. **Open them with the Read tool
and look**, the piece crops first. Check: nothing overflows or overlaps, the piece is visible
without scrolling far, labels are readable, the data colors mean what they should, the dark theme
is intact, and the page looks like the reference lesson's sibling. Then operate the piece in your
head against the data: does "try this" do what the text says? For a state you cannot see in the
default screenshot, `node web/scripts/shot.mjs` takes one of any element. Fix what is wrong and
run the gate again. A passing check does not mean the page looks right.

## 9. Media (star lessons)

If `curriculum.json` marks the lesson as a star, follow the `capture-media` skill, then embed the
GIF in the lesson README.

## 10. Review loop

Set `status: ready`, run the gate, then follow the `review-lesson` skill: a `lesson-reviewer`
agent and a `visual-reviewer` agent, given the lesson id only, never your own reasoning. Fix every
must-fix and the cheap should-fixes, rerun the gate, and review again. At most three rounds. When
a round returns zero must-fix findings, set `status: reviewed`. Anything left goes under "Known
gaps" in your status file.

## 11. Ship

```bash
pnpm check:lesson <lessonId> --block Bxx
git add -A && git commit -m "feat(Bxx): <lesson title>"
git fetch origin main && git merge --no-edit origin/main
git push -u origin HEAD
```

Then open a pull request to `main`. It can be merged once its check "pnpm check" passes. Never push
to `main` itself.

Update your status file (the lesson's row, decisions, kit candidates, known gaps) in the same
commit. Then start the next lesson at step 1.

## If you run out of time

A finished lesson beats two half lessons. Finish the star piece and the current lesson properly,
leave the others unstarted (the course map shows them as planned), and say so in your status file.
