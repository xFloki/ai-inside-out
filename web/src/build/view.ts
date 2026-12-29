/** The ranges of the picture, and the calls that fill it. */
import type { DrawRequest, DrawResult, Value } from './python/python';

export interface View {
  x: [number, number];
  y: [number, number];
  w: [number, number];
  b: [number, number];
  ticksX: number[];
  ticksY: number[];
  ticksW: number[];
  ticksB: number[];
  curveX: number[];
  cols: number;
  rows: number;
}

const CURVE = 41;
const COLS = 36;
const ROWS = 26;

function makeView(ranges: Pick<View, 'x' | 'y' | 'w' | 'b'>): View {
  const whole = ([lo, hi]: [number, number]) => {
    const all = [];
    for (let t = Math.ceil(lo); t <= hi; t++) all.push(t);
    return all;
  };
  const { x, y, w, b } = ranges;
  return {
    ...ranges,
    ticksX: whole(x),
    ticksY: whole(y),
    ticksW: whole(w).filter((t) => t < w[1] - 0.4),
    ticksB: whole(b).filter((t) => t < b[1] - 0.4),
    curveX: Array.from({ length: CURVE }, (_, i) => x[0] + ((x[1] - x[0]) * i) / (CURVE - 1)),
    cols: COLS,
    rows: ROWS,
  };
}

export const VIEWS = {
  three: makeView({ x: [-0.5, 3.5], y: [-0.5, 4.5], w: [-2, 3], b: [-1, 4] }),
  twenty: makeView({ x: [-2.5, 2.5], y: [-2.5, 3.5], w: [-3, 3], b: [-3, 3] }),
};

/** The middle of every cell of the loss map, row by row from the top. */
export function mapRows(v: View): number[][] {
  const rows = [];
  for (let r = 0; r < v.rows; r++)
    for (let c = 0; c < v.cols; c++)
      rows.push([
        v.w[0] + ((c + 0.5) / v.cols) * (v.w[1] - v.w[0]),
        v.b[1] - ((r + 0.5) / v.rows) * (v.b[1] - v.b[0]),
      ]);
  return rows;
}

export function askFor(v: View, xs: number[], w: number, b: number): DrawRequest['ask'] {
  return {
    curve: ['predict', v.curveX.map((x) => [x, w, b])],
    heights: ['predict', xs.map((x) => [x, w, b])],
    loss: ['loss', [[w, b]]],
    slope: ['gradient', [[w, b]]],
  };
}

const number = (v: Value | undefined): number | null => (typeof v === 'number' ? v : null);
/** A row of numbers, or null when the function is missing or gave no number at all. */
export function numbers(values: Value[] | undefined): (number | null)[] | null {
  const row = values?.map(number);
  return row?.some((v) => v !== null) ? row : null;
}

export function readDrawing(got: DrawResult) {
  const slope = got.slope?.[0];
  const [gw, gb] = Array.isArray(slope) ? slope.map(number) : [null, null];
  return {
    curve: numbers(got.curve),
    heights: numbers(got.heights),
    loss: number(got.loss?.[0]),
    slope: gw !== null && gb !== null ? ([gw, gb] as [number, number]) : null,
  };
}

type Spot = readonly [x: number, y: number];
/** Rings are drawn where the shaded value crosses these. */
const LEVELS = [0.12, 0.24, 0.36, 0.48, 0.6, 0.72, 0.84];

/**
 * The loss map as shades from 0 (the lowest loss on it) to 1, and rings of equal loss as line
 * segments in grid units. The scale is logarithmic: the floor of a valley needs finer steps than
 * its walls. Cells without a value count as the highest.
 */
export function shade(map: readonly (number | null)[], cols: number, rows: number) {
  const known = map.filter((v): v is number => v !== null);
  const low = Math.min(...known);
  const spread = Math.max(...known) - low;
  const shares = map.map((v) =>
    v === null ? 1 : spread === 0 ? 0 : Math.log1p(((v - low) / spread) * 60) / Math.log(61),
  );
  const rings = LEVELS.map((level) => {
    const ring: [Spot, Spot][] = [];
    for (let y = 0; y < rows - 1; y++)
      for (let x = 0; x < cols - 1; x++) {
        // The corners of one square of the grid, and where the level crosses its sides.
        const corners: Spot[] = [
          [x, y],
          [x + 1, y],
          [x + 1, y + 1],
          [x, y + 1],
        ];
        const value = ([cx, cy]: Spot) => shares[cy * cols + cx];
        const crossings: Spot[] = [];
        corners.forEach((from, i) => {
          const to = corners[(i + 1) % 4];
          const [a, b] = [value(from), value(to)];
          if (a < level === b < level) return;
          const t = (level - a) / (b - a);
          crossings.push([from[0] + t * (to[0] - from[0]), from[1] + t * (to[1] - from[1])]);
        });
        for (let i = 0; i + 1 < crossings.length; i += 2)
          ring.push([crossings[i], crossings[i + 1]]);
      }
    return ring;
  });
  return { shares, rings };
}
