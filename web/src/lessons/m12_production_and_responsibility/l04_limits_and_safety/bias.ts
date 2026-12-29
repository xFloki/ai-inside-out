/** The shape of bias.json and the arithmetic of removing a direction, for the two pieces. */

export interface Job {
  word: string;
  /** Cosine with the direction: above 0 is closer to she, below 0 closer to he. */
  lean: number;
  /** Share of women in this occupation, in percent. */
  women: number;
  neighbors: string[];
}

export interface Histogram {
  accuracy: number;
  she: number[];
  he: number[];
}

export interface BiasData {
  correlation: number;
  jobs: Job[];
  leftover: { before: Histogram; after: Histogram };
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
