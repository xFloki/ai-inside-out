/**
 * What the open problems remember, in this browser only: the learner's answers, the points they
 * ticked, the hints they opened, and which worked answers they have seen.
 *
 *   localStorage["aio:think:final:v1"] =
 *     { "text": { "<problemId>": "…" }, "ticks": { "<problemId>": [0, 2] },
 *       "hints": { "<problemId>": 1 }, "done": ["<problemId>"] }
 *
 * The key and the names `text` and `done` follow the coding exercises (`aio:build:…:v1`).
 */
export const THINK_KEY = 'aio:think:final:v1';

/** A worked answer opens after this many words of your own, or after the last hint. */
export const MIN_WORDS = 15;

export interface ThinkState {
  text: Record<string, string>;
  ticks: Record<string, number[]>;
  hints: Record<string, number>;
  /** Problems whose worked answer has been opened. */
  done: string[];
}

export function emptyThink(): ThinkState {
  return { text: {}, ticks: {}, hints: {}, done: [] };
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const isCount = (value: unknown): value is number => Number.isInteger(value) && Number(value) >= 0;

/** Reads whatever is in storage and keeps only the well-formed parts. */
export function parseThink(raw: string | null | undefined): ThinkState {
  const out = emptyThink();
  let value: unknown;
  try {
    value = JSON.parse(raw ?? '');
  } catch {
    return out;
  }
  if (!isRecord(value)) return out;
  if (isRecord(value.text)) {
    for (const [id, text] of Object.entries(value.text)) {
      if (typeof text === 'string') out.text[id] = text;
    }
  }
  if (isRecord(value.ticks)) {
    for (const [id, ticks] of Object.entries(value.ticks)) {
      if (Array.isArray(ticks)) out.ticks[id] = [...new Set(ticks.filter(isCount))];
    }
  }
  if (isRecord(value.hints)) {
    for (const [id, count] of Object.entries(value.hints)) {
      if (isCount(count)) out.hints[id] = count;
    }
  }
  if (Array.isArray(value.done)) {
    out.done = [...new Set(value.done.filter((id): id is string => typeof id === 'string'))];
  }
  return out;
}

export function readThink(): ThinkState {
  try {
    return parseThink(localStorage.getItem(THINK_KEY));
  } catch {
    return emptyThink(); // On the server, or where storage is blocked.
  }
}

export function writeThink(state: ThinkState): void {
  try {
    localStorage.setItem(THINK_KEY, JSON.stringify(state));
  } catch {
    // Storage is full or blocked: the page works, it just does not remember.
  }
}

export function countWords(text: string): number {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

/** May the worked answer be opened? After an honest try, or when every hint has been used. */
export function canCompare(text: string, hintsOpen: number, hintsTotal: number): boolean {
  return countWords(text) >= MIN_WORDS || hintsOpen >= hintsTotal;
}
