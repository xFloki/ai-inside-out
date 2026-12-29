/**
 * Design tokens for canvas drawing. A canvas cannot read CSS variables, so these
 * helpers resolve a token on an element once and mix colors in JavaScript.
 */
export type Rgb = [number, number, number];

/** Resolve a color token (e.g. "--c-vector") as it applies to `el`. */
export function tokenRgb(el: Element, token: string): Rgb {
  const value = getComputedStyle(el).getPropertyValue(token).trim();
  const ctx = document.createElement('canvas').getContext('2d');
  if (!ctx || !value) return [128, 128, 128];
  ctx.fillStyle = value; // the canvas normalizes any CSS color to #rrggbb or rgba()
  const normalized = ctx.fillStyle as string;
  if (normalized.startsWith('#')) {
    const n = parseInt(normalized.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  const parts = normalized.match(/[\d.]+/g)?.map(Number) ?? [128, 128, 128];
  return [parts[0], parts[1], parts[2]];
}

/** Color between `from` (t = 0) and `to` (t = 1) as a CSS string. */
export function mixRgb(from: Rgb, to: Rgb, t: number): string {
  const k = Math.min(1, Math.max(0, t));
  const c = (i: number) => Math.round(from[i] + (to[i] - from[i]) * k);
  return `rgb(${c(0)} ${c(1)} ${c(2)})`;
}
