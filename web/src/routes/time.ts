/**
 * How long a lesson takes, estimated from what is in it. No learner has been timed yet: the
 * paces below are assumptions, kept in one place so that real timings can replace them.
 *
 *   play: read the page, use every piece, answer the questions.
 *   full: the same, plus read the code listings closely and do the written exercises.
 */

export interface LessonTime {
  play: number;
  full: number;
}

export const PACE = {
  /** Technical prose with formulas, read to be understood. */
  wordsPerMinute: 150,
  /** One interactive piece: its "try this" and some playing. */
  piece: 4,
  /** One quiz, prediction, ordering or fill-in question. */
  question: 1.5,
  /** One listing of real code, read line by line. */
  listing: 3,
  exercise: { 'warm-up': 5, practice: 15, stretch: 40 } as Record<string, number>,
} as const;

/** `WriteCode` is left out on purpose: writing a function takes longer than answering a question,
 *  so it gets the time of a piece. */
const CHECKS = /<(?:Quiz|Predict|OrderSteps|FillCode)\b/g;
const ISLANDS = /\bclient:(?:load|visible|idle|only|media)\b/g;

/** The words a reader reads: no imports, code blocks, tags, props or expressions. */
export function proseWords(body: string): number {
  return body
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/^import\s.*$/gm, ' ')
    .replace(
      /<\/?[A-Za-z](?:[^>"'{]|"[^"]*"|'[^']*'|\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})*>/g,
      ' ',
    )
    .split(/\s+/)
    .filter((word) => /[\p{L}\p{N}]/u.test(word)).length;
}

export function lessonTime(body: string | undefined): LessonTime {
  // A folded side topic is extra: it isn't part of the time a lesson asks for.
  const source = (body ?? '').replace(/<Optional\b[\s\S]*?<\/Optional>/g, ' ');
  const count = (pattern: RegExp) => (source.match(pattern) ?? []).length;
  const questions = count(CHECKS);
  // Every question is an island too, so what is left is the pieces.
  const pieces = Math.max(0, count(ISLANDS) - questions);
  const listings = count(/<CodeFromRepo\b/g);
  const exercises = [...source.matchAll(/<Exercise\b[^>]*/g)].reduce((sum, [tag]) => {
    const level = tag.match(/difficulty="([^"]+)"/)?.[1] ?? 'practice';
    return sum + (PACE.exercise[level] ?? PACE.exercise.practice);
  }, 0);
  const play =
    proseWords(source) / PACE.wordsPerMinute + pieces * PACE.piece + questions * PACE.question;
  return { play: Math.max(5, play), full: Math.max(5, play + listings * PACE.listing + exercises) };
}

export function addTimes(times: LessonTime[]): LessonTime {
  return times.reduce((a, b) => ({ play: a.play + b.play, full: a.full + b.full }), {
    play: 0,
    full: 0,
  });
}

/** 23 -> "25 min", 62 -> "1 h", 100 -> "1 h 40 min", 400 -> "7 h". Never more exact than it is. */
export function timeLabel(minutes: number): string {
  if (minutes >= 180) return `${Math.round(minutes / 60)} h`;
  const rounded = minutes < 60 ? Math.round(minutes / 5) * 5 : Math.round(minutes / 10) * 10;
  if (rounded < 60) return `${Math.max(5, rounded)} min`;
  const rest = rounded % 60;
  return `${Math.floor(rounded / 60)} h${rest ? ` ${rest} min` : ''}`;
}
