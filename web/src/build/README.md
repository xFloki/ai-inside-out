# Exercises you program step by step

`/build/gradient-descent/` is the first one. The learner writes five short functions in the page;
real Python runs them in the browser, their own functions draw the picture, and a teacher says what
the code did.

`/build/ghost-driver/` is a game: you drive a lap, your Python learns from it, and a ghost drives.

| File                                     | What it does                                                                                     |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `exercise.ts`                            | What a step is made of: task, starter, solution, hints, questions, the calls to check            |
| `line-fit.ts`                            | The exercise itself: five steps, and the known mistakes each one recognizes                      |
| `teacher.ts`                             | Explains Python errors, and says in a sentence what a line did                                   |
| `python/harness.py`                      | Runs the code inside Pyodide, records every line with its values, stops endless loops            |
| `python/worker.js`, `python.ts`          | The worker Python runs in, and the page's side of it                                             |
| `Workbench.svelte`                       | The page of any exercise: steps, editor, teacher, "Watch it run". The picture comes from outside |
| `LineFit.svelte`, `LineStage.svelte`     | This exercise put together, and its picture: it reads `Bench` and asks `python.draw`             |
| `Editor.svelte`, `Picture.svelte`        | CodeMirror with the data colors, and the drawing                                                 |
| `view.ts`, `store.ts`                    | Ranges, loss map and rings; the code saved in this browser (`aio:build:<exerciseId>:v1`)         |
| `line-fit.test.ts`                       | Runs starters, solutions and about 40 known mistakes in real Python                              |
| `python/shared.ts`, `write-code.test.ts` | One Python per page for `WriteCode`, the short exercise inside lessons (see `src/kit/README.md`) |
| `Code.svelte`                            | Code to read, with long lines wrapped to the right of where they start                           |
| `statement/`                             | Another exercise, a tool for a bank statement. See below                                         |

`/build/grpo/` is the second one, for m10 l04. `grpo.ts` has its steps, `GrpoStage.svelte` its picture
and `grpo-run.ts` the training: the learner's `pushes` and `leash` drive the lesson's own small language
model. `grpo.test.ts` also trains it with the solutions.

The game lives in `ghost/`:

| File                            | What it does                                                                                    |
| ------------------------------- | ----------------------------------------------------------------------------------------------- |
| `ghost.ts`, `ghost.test.ts`     | The five steps, the ready-made Python, the known mistakes, and their tests in real Python       |
| `track.ts`, `game.ts`           | The road, the car, the sheep and what a driver sees. No clock and no drawing                    |
| `GhostStage.svelte`, `world.ts` | The game on screen. It asks the learner's `press` for a key ten times a second                  |
| `garage.svelte.ts`              | The laps you drove, kept in this browser, and one you can borrow                                |
| `learner.ts`, `drivers.ts`      | The same math in TypeScript for checks, and simulated drivers                                   |
| `measure.ts`, `measured.json`   | 60 simulated drivers behind every percentage in the text: `node web/src/build/ghost/measure.ts` |

Rules that keep it honest:

- **The picture never does the exercise's math.** It shows what the learner's functions return.
- **The teacher is not a language model**, and the page says so. It costs nothing and sends nothing.
- **Every message about a mistake has a test** that makes that mistake.
- Pyodide's files come from `node_modules` through `src/pages/py/[file].ts`, about 6 MB to download
  once. Nothing is loaded from another host.

To add an exercise, write a file like `line-fit.ts` with its test, a picture like `LineStage.svelte`,
a component like `LineFit.svelte` that joins them, and a page like
`src/pages/build/gradient-descent.astro`. The picture may ask for thousands of calls: put them in one
`python.draw` request, as many rows of one question, because every request crosses to the worker.
`watchNote` says in one sentence what the recorded call is about. Pick a call where the unfinished code
gives a wrong answer. `pictureFirst` puts the picture above the code on a phone.

A single request may run 200,000 lines of the learner's code before it is stopped; `limit` raises
that. `given` holds Python that is ready for the learner and is neither shown line by line nor counted.

The workbench takes `after`, a
snippet shown below the steps with the learner's code, and `inRepo={false}` when no lesson in the
repository holds the same code.

## A project for daily life: `/build/bank-statement/`

The learner writes naive Bayes and one line of active learning, and then uses them on a real bank
statement. The file never leaves the browser and is not stored.

| File in `statement/`                       | What it does                                                                            |
| ------------------------------------------ | --------------------------------------------------------------------------------------- |
| `statement.ts`, `statement.test.ts`        | The five steps, their known mistakes, and the claims in the texts, measured             |
| `sample.ts`                                | Made-up statements from a seed. The page uses seed 7                                    |
| `table.ts`                                 | Reads a bank's CSV (separators, commas, encodings, columns) and writes one              |
| `size.ts`                                  | Cuts a long statement into calls that fit Python's limit                                |
| `trust.ts`                                 | When the tool may decide alone. `trust.test.ts` measures it on other seeds              |
| `StatementStage.svelte`, `SortMine.svelte` | The picture of each step, and the tool. The tool's guesses come from the learner's code |

## A game to play first: `/build/dungeon/`

A small dungeon crawler whose maps are made in the page. There is nothing to program yet: it is the
playable part, and the programming steps come after people have tried it.

Traps, archers and barrels always show one turn ahead which cells they will hit: `Game.danger(cell)` in
`game.ts` is the one place that says so. A new trap has to go through it.

| File in `dungeon/`                    | What it does                                                                               |
| ------------------------------------- | ------------------------------------------------------------------------------------------ |
| `map.ts`                              | The two builders: rules and dice, or counts learned from one drawing. Also the path search |
| `examples.ts`                         | The three drawings, made by hand                                                           |
| `game.ts`                             | The rules, one turn at a time. You and the simulated players use the same ones             |
| `workshop.ts`                         | Throws away maps without a way out, and measures the rest with 40 simulated players        |
| `world.ts`                            | The dungeon in Three.js                                                                    |
| `DungeonGame.svelte`                  | The page: the game, the maps that were tried, the drawing, the comparison                  |
| `MapThumb.svelte`, `MapEditor.svelte` | A map from above, and the drawing you can change                                           |
| `dungeon.test.ts`                     | The rules of the game, and every number the page states                                    |
