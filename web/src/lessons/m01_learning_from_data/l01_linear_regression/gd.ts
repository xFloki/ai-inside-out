/**
 * Linear regression and gradient descent, in TypeScript.
 *
 * A line-for-line port of the lesson's Python
 * (lessons/m01_learning_from_data/l01_linear_regression/linear_regression.py and
 * gradient_descent.py), so the piece can recompute everything live when you drag a
 * point or change the learning rate. gd.test.ts checks this port against the
 * numbers the Python export wrote, which is what lets the piece say "real data".
 *
 * The last part of the file is not in the Python: three small helpers the pieces
 * need to show a run that diverges (where the loss starts to rise, how to print
 * a number like 1e15, how to cut a line at the edge of a plot).
 */

export type Point = readonly [x: number, y: number];

export interface Params {
  w: number;
  b: number;
}

export interface History {
  /** Index 0 is the start; index k is the state after k steps. */
  w: number[];
  b: number[];
  loss: number[];
}

/** The model: a straight line. */
export function predict(x: number, w: number, b: number): number {
  return w * x + b;
}

/** Mean squared error of the line (w, b) on the points. */
export function mseLoss(points: readonly Point[], w: number, b: number): number {
  let total = 0;
  for (const [x, y] of points) {
    const error = predict(x, w, b) - y;
    total += error * error;
  }
  return total / points.length;
}

/** Slope of the loss along each knob: [dL/dw, dL/db]. */
export function gradients(points: readonly Point[], w: number, b: number): [number, number] {
  let gradW = 0;
  let gradB = 0;
  for (const [x, y] of points) {
    const error = predict(x, w, b) - y;
    gradW += 2 * error * x;
    gradB += 2 * error;
  }
  return [gradW / points.length, gradB / points.length];
}

/** The best (w, b) in one step: least squares for one input. */
export function fitClosedForm(points: readonly Point[]): Params {
  const n = points.length;
  let xMean = 0;
  let yMean = 0;
  for (const [x, y] of points) {
    xMean += x / n;
    yMean += y / n;
  }
  let covariance = 0;
  let variance = 0;
  for (const [x, y] of points) {
    covariance += ((x - xMean) * (y - yMean)) / n;
    variance += ((x - xMean) * (x - xMean)) / n;
  }
  const w = variance === 0 ? 0 : covariance / variance;
  return { w, b: yMean - w * xMean };
}

/** Start at `start` and take `steps` steps downhill, each `lr` times the gradient. */
export function gradientDescent(
  points: readonly Point[],
  start: Params,
  lr: number,
  steps: number,
): History {
  let { w, b } = start;
  const history: History = { w: [w], b: [b], loss: [mseLoss(points, w, b)] };
  for (let i = 0; i < steps; i++) {
    const [gradW, gradB] = gradients(points, w, b);
    w -= lr * gradW;
    b -= lr * gradB;
    history.w.push(w);
    history.b.push(b);
    history.loss.push(mseLoss(points, w, b));
  }
  return history;
}

/**
 * The loss is a bowl. Its curvature is the Hessian
 *
 *   [[2·mean(x²), 2·mean(x)],
 *    [2·mean(x),  2        ]]
 *
 * which depends on the x values only. This returns its two eigenvalues
 * (largest first) and the angle of the steepest axis in the (w, b) plane.
 */
export function curvature(points: readonly Point[]): {
  lambdaMax: number;
  lambdaMin: number;
  /** Angle of the steepest direction, in radians from the w axis. */
  angle: number;
} {
  const n = points.length;
  let mx = 0;
  let mxx = 0;
  for (const [x] of points) {
    mx += x / n;
    mxx += (x * x) / n;
  }
  const a = 2 * mxx;
  const c = 2 * mx;
  const d = 2;
  const mean = (a + d) / 2;
  const spread = Math.sqrt(((a - d) / 2) ** 2 + c * c);
  const lambdaMax = mean + spread;
  const lambdaMin = mean - spread;
  // Eigenvector of the largest eigenvalue.
  const angle = Math.abs(c) < 1e-12 ? (a >= d ? 0 : Math.PI / 2) : Math.atan2(lambdaMax - a, c);
  return { lambdaMax, lambdaMin, angle };
}

/** The largest learning rate for which gradient descent still converges: 2 / λ_max. */
export function stableLearningRateLimit(points: readonly Point[]): number {
  return 2 / curvature(points).lambdaMax;
}

/**
 * The set of lines whose loss is exactly `excess` above the minimum is an
 * ellipse in the (w, b) plane. Returns its two radii, along the steepest axis
 * and across it.
 */
export function contourRadii(
  points: readonly Point[],
  excess: number,
): { steep: number; shallow: number } {
  const { lambdaMax, lambdaMin } = curvature(points);
  // loss - minimum = (λ / 2) · distance² along each axis of the bowl.
  return {
    steep: Math.sqrt((2 * excess) / lambdaMax),
    shallow: Math.sqrt((2 * excess) / Math.max(lambdaMin, 1e-9)),
  };
}

// ── Showing a run that diverges ──

/**
 * The first step from which every step lands higher than the one before it:
 * 1 when the loss rises from the very first step, null when the last step of
 * the run still went down. `loss[k]` is the loss after k steps.
 */
export function risingFrom(loss: readonly number[]): number | null {
  let first: number | null = null;
  for (let step = loss.length - 1; step >= 1; step--) {
    if (!(loss[step] > loss[step - 1])) break;
    first = step;
  }
  return first;
}

/**
 * Prints a value that may have left any sensible range. Below 100,000 it is
 * `small(x)`; above, two significant digits and a power of ten, the way Python
 * prints it: 1.1e15. Infinity and NaN print as "∞" and "–".
 */
export function fmtHuge(x: number, small: (x: number) => string): string {
  if (Number.isNaN(x)) return '–';
  if (!Number.isFinite(x)) return x > 0 ? '∞' : '−∞';
  if (Math.abs(x) < 1e5) return small(x);
  return x.toExponential(1).replace('-', '−').replace('e+', 'e');
}

/** A rectangle in data units: the part of a plot that is in view. */
export interface Box {
  x: readonly [number, number];
  y: readonly [number, number];
}

/** Whether the point lies inside the box, edges included. */
export function inBox(p: readonly [number, number], box: Box): boolean {
  return p[0] >= box.x[0] && p[0] <= box.x[1] && p[1] >= box.y[0] && p[1] <= box.y[1];
}

/**
 * The part of the segment a → b that lies inside the box, or null when none of
 * it does. This is drawing geometry, not part of the Python: a diverging run
 * reaches values like 1e15, which no renderer can place, so the pieces cut
 * every line at the edge of the plot in data units and draw only what is left.
 * An end that was cut sits exactly on the edge it was cut at.
 */
export function clipSegment(
  a: readonly [number, number],
  b: readonly [number, number],
  box: Box,
): [[number, number], [number, number]] | null {
  if (![a[0], a[1], b[0], b[1]].every(Number.isFinite)) return null;
  const d = [b[0] - a[0], b[1] - a[1]];
  let t0 = 0;
  let t1 = 1;
  let enter: [axis: number, value: number] | null = null;
  let leave: [axis: number, value: number] | null = null;
  for (const axis of [0, 1]) {
    const [lo, hi] = axis === 0 ? box.x : box.y;
    if (d[axis] === 0) {
      if (a[axis] < lo || a[axis] > hi) return null;
      continue;
    }
    // Where the segment crosses into and out of this axis's range, as fractions of a → b.
    const [near, far] = d[axis] > 0 ? [lo, hi] : [hi, lo];
    const tIn = (near - a[axis]) / d[axis];
    const tOut = (far - a[axis]) / d[axis];
    if (tIn > t0) {
      t0 = tIn;
      enter = [axis, near];
    }
    if (tOut < t1) {
      t1 = tOut;
      leave = [axis, far];
    }
  }
  if (t0 > t1) return null;
  const at = (t: number, cut: [number, number] | null): [number, number] => {
    const p: [number, number] = [a[0] + t * d[0], a[1] + t * d[1]];
    if (cut) p[cut[0]] = cut[1];
    return p;
  };
  return [at(t0, enter), at(t1, leave)];
}
