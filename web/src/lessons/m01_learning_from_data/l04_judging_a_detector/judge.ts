/** The TypeScript twin of judge.py. judge.test.ts checks it against numbers computed in Python. */

export const LESSON = 'm01_learning_from_data/l04_judging_a_detector';

/** One score per message, higher is more suspicious. Spam and real messages apart, both sorted. */
export interface Groups {
  spam: number[];
  real: number[];
}
export interface ScoreData {
  train_share: number;
  words: { val: Groups; test: Groups };
  digits: { val: Groups; test: Groups };
  reference: {
    z: number;
    share: number;
    recall: number;
    precision: number;
    accuracy: number;
    cost: number;
  }[];
}

/** What happens to 1,000 messages. */
export interface Counts {
  caught: number;
  missed: number;
  falseAlarms: number;
  leftAlone: number;
}

const shareAbove = (values: number[], threshold: number) =>
  values.reduce((n, v) => n + Number(v > threshold), 0) / values.length;

/** The detector on 1,000 messages of which `share` are spam. */
export function judge(groups: Groups, threshold: number, share: number): Counts {
  const recall = shareAbove(groups.spam, threshold);
  const disturbed = shareAbove(groups.real, threshold);
  const spam = 1000 * share;
  return {
    caught: spam * recall,
    missed: spam * (1 - recall),
    falseAlarms: (1000 - spam) * disturbed,
    leftAlone: (1000 - spam) * (1 - disturbed),
  };
}

export const recall = (c: Counts) => c.caught / (c.caught + c.missed);
/** NaN when there are no alarms at all: there is nothing to be right or wrong about. */
export const precision = (c: Counts) => c.caught / (c.caught + c.falseAlarms);
export const accuracy = (c: Counts) => (c.caught + c.leftAlone) / 1000;
export const cost = (c: Counts, priceMissed: number, priceFalseAlarm: number) =>
  c.missed * priceMissed + c.falseAlarms * priceFalseAlarm;

/** Logits from -9 to 9 in half steps: the places where the slider can stand. */
export const STOPS = Array.from({ length: 37 }, (_, i) => -9 + i / 2);
export const sigmoid = (z: number) => 1 / (1 + Math.exp(-z));

export function cheapest(
  groups: Groups,
  share: number,
  priceMissed: number,
  priceFalseAlarm: number,
): number {
  let best = STOPS[0];
  let low = Infinity;
  for (const stop of STOPS) {
    const bill = cost(judge(groups, stop, share), priceMissed, priceFalseAlarm);
    if (bill < low) [best, low] = [stop, bill];
  }
  return best;
}

/** How many messages fall between each pair of neighboring stops. Outliers join the end bins. */
export function histogram(values: number[]): number[] {
  const bins = new Array<number>(STOPS.length - 1).fill(0);
  for (const v of values) {
    // The bin (a, b] holds what an alarm at `a` catches and an alarm at `b` does not.
    const i = Math.ceil((v + 9) * 2) - 1;
    bins[Math.max(0, Math.min(bins.length - 1, i))]++;
  }
  return bins;
}

/** One point per threshold that changes an answer, from strict to loose. */
export function sweep(groups: Groups, share: number) {
  const stops = [...new Set([...groups.spam, ...groups.real])].sort((a, b) => b - a);
  return stops.slice(1).map((threshold) => {
    const c = judge(groups, threshold, share);
    return {
      recall: recall(c),
      precision: precision(c),
      disturbed: c.falseAlarms / (1000 * (1 - share)),
    };
  });
}
