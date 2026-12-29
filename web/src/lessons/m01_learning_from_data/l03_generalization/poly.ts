/**
 * Evaluating the polynomials that Python fitted, mirroring `predict` and `mse` in
 * lessons/m01_learning_from_data/l03_generalization/polyfit.py.
 * The fits themselves come from fits.json; poly.test.ts checks this file against it.
 */

/** Value at x of the polynomial with weights w = [w0, w1, …]: w0 + w1·x + w2·x² + … (Horner's rule). */
export function evalPoly(w: readonly number[], x: number): number {
  let y = 0;
  for (let j = w.length - 1; j >= 0; j--) y = y * x + w[j];
  return y;
}

export function mse(w: readonly number[], xs: readonly number[], ys: readonly number[]): number {
  let total = 0;
  for (let i = 0; i < xs.length; i++) total += (evalPoly(w, xs[i]) - ys[i]) ** 2;
  return total / xs.length;
}

const SUPERSCRIPTS: Record<string, string> = {
  '-': '⁻',
  '0': '⁰',
  '1': '¹',
  '2': '²',
  '3': '³',
  '4': '⁴',
  '5': '⁵',
  '6': '⁶',
  '7': '⁷',
  '8': '⁸',
  '9': '⁹',
};

/** 10 to the power e, written the short way: "1", "10", "10²", "10⁻³". */
export function powerOfTenLabel(e: number): string {
  if (e === 0) return '1';
  if (e === 1) return '10';
  return `10${String(e)
    .split('')
    .map((ch) => SUPERSCRIPTS[ch])
    .join('')}`;
}

/** 10 to the power e as a plain number for an axis tick: "0.001", "1", "1,000". */
export function decadeLabel(e: number): string {
  return e < 0 ? (10 ** e).toFixed(-e) : (10 ** e).toLocaleString('en-US');
}

/** Label for a regularization strength: "off" for 0, otherwise a power of ten such as "10⁻³". */
export function lamLabel(lam: number): string {
  return lam === 0 ? 'off' : powerOfTenLabel(Math.round(Math.log10(lam)));
}
