/** One Python for all the `WriteCode` exercises of a page. It starts the first time one asks. */
import { PythonRunner, type RunnerState } from './python';

let runner: PythonRunner | null = null;
let last: RunnerState | null = null;
const listeners = new Set<(state: RunnerState) => void>();

/** Starts Python if nobody has, or tries again after a failed download. */
export function startPython(): PythonRunner {
  if (!runner) {
    runner = new PythonRunner((state) => {
      last = state;
      for (const listen of listeners) listen(state);
    });
  } else if (last?.kind === 'failed') runner.retry();
  return runner;
}

/** Calls `listen` on every change of Python's state, and at once if it has one. */
export function onPython(listen: (state: RunnerState) => void): () => void {
  listeners.add(listen);
  if (last) listen(last);
  return () => listeners.delete(listen);
}
