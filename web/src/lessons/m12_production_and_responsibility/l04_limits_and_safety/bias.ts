/** The shape of bias.json and the arithmetic of removing a direction, for the two pieces. */

export interface Job {
  word: string;
  /** Cosine with the direction: above 0 is closer to she, below 0 closer to he. */
  lean: number;
  /** Share of women in this occupation, in percent. */
  women: number;
  /** The row of the survey that the word stands for. */
  row: string;
  neighbors: string[];
}

export interface Pair {
  words: [string, string];
  /** She-word minus he-word along the direction, before it is removed. */
  before: number;
  /** After removing it: the same along what the other pairs share. Above 0 is a right guess. */
  after: number;
}

export interface BiasData {
  correlation: number;
  /** The jobs along what the cleaned pairs share, and how often a coin gets that far. */
  second: { correlation: number; coin: number };
  /** Share of pairs guessed right when a coin picks the sides. */
  coin: number;
  jobs: Job[];
  pairs: Pair[];
}

/** The lean of a unit vector after taking out a share of its part along the direction. */
export function leanAfter(lean: number, share: number): number {
  const left = lean * (1 - share);
  return left / Math.sqrt(1 - lean * lean + left * left);
}

export function correlation(xs: number[], ys: number[]): number {
  const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
  const mx = mean(xs);
  const my = mean(ys);
  let xy = 0;
  let xx = 0;
  let yy = 0;
  xs.forEach((x, i) => {
    xy += (x - mx) * (ys[i] - my);
    xx += (x - mx) ** 2;
    yy += (ys[i] - my) ** 2;
  });
  return xx === 0 ? 0 : xy / Math.sqrt(xx * yy);
}
