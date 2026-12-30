/** Pixel coordinates for a square piece of the plane centered on the origin. */
import type { Vec2 } from './linalg';

export interface PlaneScale {
  /** Side of the square drawing, in pixels. */
  size: number;
  /** The drawing shows [-range, range] on both axes. */
  range: number;
  /** Pixels per unit. */
  unit: number;
  x(v: number): number;
  y(v: number): number;
  /** Pixel position inside the drawing -> plane coordinates. */
  toPlane(px: number, py: number): Vec2;
}

export function planeScale(size: number, range: number, pad = 10): PlaneScale {
  const unit = (size - 2 * pad) / (2 * range);
  const mid = size / 2;
  return {
    size,
    range,
    unit,
    x: (v) => mid + v * unit,
    y: (v) => mid - v * unit,
    toPlane: (px, py) => [(px - mid) / unit, (mid - py) / unit],
  };
}

/** "(3, 1)" with trailing zeros dropped: the way a vector is written in the prose. */
export function vecLabel(v: Vec2, digits = 2): string {
  return `(${num(v[0], digits)}, ${num(v[1], digits)})`;
}

/** A number with at most `digits` decimals, no trailing zeros and no "-0". */
export function num(value: number, digits = 2): string {
  const rounded = Number(value.toFixed(digits));
  return String(Object.is(rounded, -0) ? 0 : rounded).replace('-', '−');
}
