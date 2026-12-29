# Exercises you program step by step

`/build/gradient-descent/` is the first one. The learner writes five short functions in the page;
real Python runs them in the browser, their own functions draw the picture, and a teacher says what
the code did.

| File                              | What it does                                                                             |
| --------------------------------- | ---------------------------------------------------------------------------------------- |
| `exercise.ts`                     | What a step is made of: task, starter, solution, hints, questions, the calls to check    |
| `line-fit.ts`                     | The exercise itself: five steps, and the known mistakes each one recognizes              |
| `teacher.ts`                      | Explains Python errors, and says in a sentence what a line did                           |
| `python/harness.py`               | Runs the code inside Pyodide, records every line with its values, stops endless loops    |
| `python/worker.js`, `python.ts`   | The worker Python runs in, and the page's side of it                                     |
| `Workbench.svelte`                | The page: steps, editor, teacher, picture, "Watch it run"                                |
| `Editor.svelte`, `Picture.svelte` | CodeMirror with the data colors, and the drawing                                         |
| `view.ts`, `store.ts`             | Ranges, loss map and rings; the code saved in this browser (`aio:build:<exerciseId>:v1`) |
| `line-fit.test.ts`                | Runs starters, solutions and about 40 known mistakes in real Python                      |

Rules that keep it honest:

- **The picture never does the exercise's math.** It shows what the learner's functions return.
- **The teacher is not a language model**, and the page says so. It costs nothing and sends nothing.
- **Every message about a mistake has a test** that makes that mistake.
- Pyodide's files come from `node_modules` through `src/pages/py/[file].ts`, about 6 MB to download
  once. Nothing is loaded from another host.

To add an exercise, write a file like `line-fit.ts` and its test. `Workbench`, `Picture` and `view.ts`
still know about lines, points and the loss map; split those parts out with the second exercise.
