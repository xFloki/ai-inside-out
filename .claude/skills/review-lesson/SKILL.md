---
name: review-lesson
description: Run the fresh-eyes review loop on a lesson of the AI Inside Out course, or review one yourself with the rubric. Use after a lesson passes the gate, when asked to review or refine a lesson, and for cross-lesson passes.
---

# Review a lesson

Deterministic checks first, then a reviewer who did not write the work, then a hard stop.

## The loop (for the thread that built the lesson)

1. The gate passes: `pnpm check:lesson <lessonId>` with nothing skipped. Do not ask for a review
   of something the tools already reject.
2. Launch two agents **in parallel**, each with the lesson id and nothing else. Do not pass your
   reasoning, your plan or what you think is weak: a reviewer handed your view returns it confirmed.
   - `lesson-reviewer`: reads the page as built, runs the code, recomputes numbers.
   - `visual-reviewer`: looks at the screenshots and the captured frames.

   If those agent types are not registered in your session, start a general-purpose agent for each
   with this prompt, which is all they need:
   `Read .claude/agents/lesson-reviewer.md in the repository at <path> and follow it exactly for lesson <lessonId>.`
   (and the same with `visual-reviewer.md`).

3. Fix every **must-fix**. Fix each **should-fix** that takes under ten minutes. Note the rest.
   If you disagree with a finding, check it against the code or a source; if the reviewer is
   wrong, say why in one line in your status file and move on.
4. Run the gate again, then go to step 2 with fresh agents.
5. **Stop** when a round returns zero must-fix findings: set `status: reviewed`. Stop anyway after
   three rounds: leave `status: ready` and list what is open under "Known gaps".

Record each round in your status file: round number, counts of must-fix / should-fix / nit, and
what you changed.

## The rubric

A finding is **must-fix** if a learner would be taught something wrong, get stuck, or see
something broken. **Should-fix** if the lesson is right but weaker than it should be. **Nit** if
only an editor would notice.

1. **Correct.** Every statement, formula and number is right. The code runs and does what the
   text says. Numbers in prose match numbers in the piece and in the exported data. Anything
   wrong here is must-fix.
2. **Teaches.** One idea. Steps in an order a beginner can follow. No term used before it is
   defined, no step that needs something not yet seen. The hook question is answered by the end.
   The small example is worked, not waved at.
3. **The piece earns its place.** Playing with it shows the mechanism. The "try this" does what
   it promises. Nothing in it is decoration. A learner who only plays, without reading, learns
   something true.
4. **Looks right.** Follows `docs/DESIGN.md`. The data palette is used with its meanings. Readable
   at 360 px, no overflow, dark theme intact, reduced motion still steppable.
5. **Consistent.** The anatomy, terminology and notation of `docs/WRITING.md`. Names match the
   code. It reads like a sibling of the reference lesson and of its neighbors, and does not
   contradict them.
6. **Honest.** Real versus illustrative is labeled. Sources exist and say what is claimed. Claims
   about current models or products are dated. Limits and simplifications are stated.

## What a finding looks like

```
[must-fix] Correct · web/src/content/lessons/m04_transformer/l02_self_attention.mdx:88
The text says the attention weights for "sat" sum to 1 across the column. They sum to 1 across
the row (softmax is over keys). The heatmap in the piece is right; the sentence is wrong.
Fix: "each row sums to 1".
Evidence: recomputed from web/public/data/…/attention.json, row 2 sums to 1.0000, column 2 to 0.71.
```

Every finding has a severity, a rubric item, a file and line, what is wrong, how to fix it, and
the evidence. A reviewer that cannot point at evidence does not report the finding.

## Cross-lesson passes (integrator)

- **Cross-section pass.** Across all lessons marked `ready` or `reviewed`: terminology and notation
  drift, one concept explained in two conflicting ways, missing cross-links and prerequisites, a
  local component that appears in two or more lessons (promote it to the kit), palette misuse,
  dead links, stale status files. Fix small things directly; send larger ones to the owning block.
- **Learner walkthrough.** An agent reads the modules in order as a motivated beginner with basic
  Python and lists every place where it got lost, where a prerequisite was missing, or where a
  piece was unclear without the text.
- **Learning from the loops.** A mistake found twice in different blocks becomes one short rule in
  `AGENTS.md` or a new doctor check. That keeps the instructions short and earned.
