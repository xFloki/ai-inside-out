/**
 * Canvas helpers shared by the neural-network lessons: painting a grid of
 * numbers as a smooth field, in the colors of the design tokens.
 */

import { readToken } from '@kit';

export type Rgb = [number, number, number];

/**
 * Resolves a design token such as "--c-prob" to RGB as `el` sees it, so the
 * overrides inside an instrument apply. A canvas needs numbers; this is how
 * it gets them without a single raw color in the code.
 */
export function tokenRgb(el: Element, token: string): Rgb {
  const value = readToken(el, token);
  const ctx = document.createElement('canvas').getContext('2d');
  if (!ctx || !value) return [128, 128, 128];
  ctx.fillStyle = value; // the canvas normalizes any CSS color to hex, or to a functional form when it has alpha
  const normalized = String(ctx.fillStyle);
  if (normalized.startsWith('#')) {
    return [1, 3, 5].map((i) => parseInt(normalized.slice(i, i + 2), 16)) as Rgb;
  }
  const parts = normalized.match(/[\d.]+/g) ?? [];
  return [Number(parts[0] ?? 128), Number(parts[1] ?? 128), Number(parts[2] ?? 128)];
}

/**
 * Paints `values` (size × size, row by row from the top) onto a canvas of
 * exactly that many pixels. Each value is placed between `lo` and `hi` and
 * colored on a straight ramp from `from` to `to`. CSS scales the canvas up,
 * which smooths the cells into a continuous surface. `strength` below 1 stops
 * the ramp short of the full `to` color, for fields that fill large areas.
 */
export function paintField(
  canvas: HTMLCanvasElement,
  values: ArrayLike<number>,
  size: number,
  lo: number,
  hi: number,
  from: Rgb,
  to: Rgb,
  offset = 0,
  stride = 1,
  strength = 1,
): void {
  if (canvas.width !== size) canvas.width = size;
  if (canvas.height !== size) canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const image = ctx.createImageData(size, size);
  const px = image.data;
  const span = hi - lo || 1;
  for (let k = 0; k < size * size; k++) {
    const t = strength * Math.min(1, Math.max(0, (values[offset + k * stride] - lo) / span));
    px[k * 4] = from[0] + (to[0] - from[0]) * t;
    px[k * 4 + 1] = from[1] + (to[1] - from[1]) * t;
    px[k * 4 + 2] = from[2] + (to[2] - from[2]) * t;
    px[k * 4 + 3] = 255;
  }
  ctx.putImageData(image, 0, 0);
}
