/** Number formatting used inside instruments, so every piece prints numbers the same way. */

/** Fixed decimals with a real minus sign: fmt(-0.5, 2) -> "−0.50". */
export function fmt(x: number, digits = 2): string {
  if (!Number.isFinite(x)) return x > 0 ? '∞' : x < 0 ? '−∞' : '–';
  const s = Math.abs(x).toFixed(digits);
  // Avoid "−0.00".
  return x < 0 && Number(s) !== 0 ? `−${s}` : s;
}

/** Signed: "+0.25" / "−0.25". */
export function fmtSigned(x: number, digits = 2): string {
  const s = fmt(x, digits);
  return x > 0 && Number(s) !== 0 ? `+${s}` : s;
}

/** Probability as a percentage: 0.1234 -> "12.3%". */
export function fmtPct(p: number, digits = 1): string {
  return `${(p * 100).toFixed(digits)}%`;
}

/** Compact counts: 835000 -> "835K", 1200000 -> "1.2M". */
export function fmtCount(n: number): string {
  const abs = Math.abs(n);
  if (abs >= 1e9) return `${trim(n / 1e9)}B`;
  if (abs >= 1e6) return `${trim(n / 1e6)}M`;
  if (abs >= 1e3) return `${trim(n / 1e3)}K`;
  return String(Math.round(n));
}

/** Picks a readable precision for values of any size: 1234 -> "1,234", 0.00123 -> "0.0012". */
export function fmtAuto(x: number): string {
  if (!Number.isFinite(x)) return fmt(x);
  const abs = Math.abs(x);
  if (abs === 0) return '0';
  if (abs >= 1000) return Math.round(x).toLocaleString('en-US').replace('-', '−');
  if (abs >= 100) return fmt(x, 0);
  if (abs >= 10) return fmt(x, 1);
  if (abs >= 0.1) return fmt(x, 2);
  if (abs >= 0.001) return fmt(x, 4);
  return x.toExponential(1).replace('-', '−');
}

function trim(x: number): string {
  return x.toFixed(Math.abs(x) >= 100 ? 0 : 1).replace(/\.0$/, '');
}

/** Makes whitespace visible inside token chips: " the" -> "·the", "\n" -> "↵". */
export function showWhitespace(text: string): string {
  return text.replaceAll(' ', '·').replaceAll('\n', '↵').replaceAll('\t', '⇥');
}
