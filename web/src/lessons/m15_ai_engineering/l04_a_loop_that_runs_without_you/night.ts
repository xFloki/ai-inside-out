/** Plays the recorded night in the browser. lesson.test.ts compares every setting with play.py. */

export const LESSON = 'm15_ai_engineering/l04_a_loop_that_runs_without_you';

export interface Attempt {
  rules: { name: string; price: string } | null;
  problem: string | null;
  name?: string | null;
  price?: number | null;
}

export interface Alarm {
  time: string;
  shop: string;
  change: string;
  kind: 'layout' | 'outage';
  page: string;
  name: string;
  price: number;
  yesterday: number;
  /** The breaker had already stopped the loop when this alarm came. */
  tripped: boolean;
}

export interface Count {
  right: number;
  wrong: number;
  person: number;
  calls: number;
}

export interface Night {
  model: string;
  old_rules: { name: string; price: string };
  alarms: Alarm[];
  runs: Record<string, { attempts: Attempt[]; right: boolean }[]>;
  totals: Record<string, Record<string, Count>>;
  per_reply: { seconds: number; tokens_in: number; tokens_out: number };
}

export type Closeness = 'off' | 'yesterday' | 'yesterday-strict';

export interface Settings {
  others: boolean;
  yesterday: Closeness;
  attempts: number;
  breaker: boolean;
}

export interface Outcome {
  /** "right" and "wrong" both passed every check that was on. */
  state: 'right' | 'wrong' | 'person';
  attempts: Attempt[];
  stopped: boolean;
}

export function runName({ others, yesterday }: Pick<Settings, 'others' | 'yesterday'>): string {
  const names = ['fields'];
  if (others) names.push('others');
  if (yesterday !== 'off') names.push(yesterday);
  return names.join('+');
}

export function play(night: Night, settings: Settings): Outcome[] {
  return night.runs[runName(settings)].map((run, i) => {
    if (settings.breaker && night.alarms[i].tripped)
      return { state: 'person', attempts: [], stopped: true };
    const attempts = run.attempts.slice(0, settings.attempts);
    const passed = attempts.at(-1)?.problem === null;
    return { state: !passed ? 'person' : run.right ? 'right' : 'wrong', attempts, stopped: false };
  });
}

export function count(outcomes: Outcome[]): Count {
  const of = (state: Outcome['state']) => outcomes.filter((o) => o.state === state).length;
  return {
    right: of('right'),
    wrong: of('wrong'),
    person: of('person'),
    calls: outcomes.reduce((sum, o) => sum + o.attempts.length, 0),
  };
}

/**
 * Minutes a loop saves in one night, against doing every repair by hand. With a reviewer, every
 * proposal is read, and a wrong one is caught and done by hand. Without one, a wrong repair stays
 * in use and costs `mistake` minutes later.
 */
export function saved(
  { right, wrong }: Pick<Count, 'right' | 'wrong'>,
  minutes: { byHand: number; review: number; mistake: number },
  reviewed: boolean,
): number {
  return reviewed
    ? right * minutes.byHand - (right + wrong) * minutes.review
    : (right + wrong) * minutes.byHand - wrong * minutes.mistake;
}
