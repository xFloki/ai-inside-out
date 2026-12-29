/** What an exercise remembers in this browser: the code of each step, and which steps are done. */
export interface Saved {
  text: Record<string, string>;
  done: string[];
  /** The code each step passed with, so that later changes do not break the finished program. */
  passed: Record<string, string>;
  at: string | null;
}

export const saveKey = (exercise: string) => `aio:build:${exercise}:v1`;

/** Reads a saved value. Anything that does not have the right shape is dropped. */
export function parseSaved(raw: string | null, steps: readonly string[]): Saved {
  const saved: Saved = { text: {}, done: [], passed: {}, at: null };
  try {
    const value = JSON.parse(raw ?? 'null');
    if (value && typeof value === 'object') {
      for (const id of steps)
        for (const part of ['text', 'passed'] as const)
          if (typeof value[part]?.[id] === 'string') saved[part][id] = value[part][id];
      if (Array.isArray(value.done)) saved.done = steps.filter((id) => value.done.includes(id));
      if (steps.includes(value.at)) saved.at = value.at;
    }
  } catch {
    // A broken value is the same as none.
  }
  return saved;
}

export function load(exercise: string, steps: readonly string[]): Saved {
  try {
    return parseSaved(localStorage.getItem(saveKey(exercise)), steps);
  } catch {
    return parseSaved(null, steps);
  }
}

export function save(exercise: string, saved: Saved): void {
  try {
    localStorage.setItem(saveKey(exercise), JSON.stringify(saved));
  } catch {
    // Private windows may refuse. The exercise works without it.
  }
}
