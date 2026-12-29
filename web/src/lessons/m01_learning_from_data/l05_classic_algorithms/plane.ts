/** Small geometry helpers for the pieces of this lesson, kept apart so they can be tested. */

export const LEVELS = 10;

/**
 * One SVG path per shade of a square grid of percentages (row by row from the top left).
 * Neighboring cells of a row with the same shade share one rectangle, so 4,096 cells
 * become a few hundred.
 */
export function shadePaths(percent: number[], cells: number, size: number): string[] {
  const paths: string[] = Array(LEVELS + 1).fill('');
  const cell = size / cells;
  for (let row = 0; row < cells; row++) {
    let start = 0;
    for (let col = 1; col <= cells; col++) {
      const level = shadeOf(percent[row * cells + start]);
      if (col < cells && shadeOf(percent[row * cells + col]) === level) continue;
      const x = (start * cell).toFixed(2);
      const w = ((col - start) * cell).toFixed(2);
      paths[level] += `M${x} ${(row * cell).toFixed(2)}h${w}v${cell.toFixed(2)}h-${w}z`;
      start = col;
    }
  }
  return paths;
}

export const shadeOf = (percent: number) => Math.round((percent / 100) * LEVELS);

/** The line where a grid of percentages crosses one half: the decision boundary. */
export function halfLine(percent: number[], cells: number, size: number): string {
  const cell = size / cells;
  const yes = (row: number, col: number) => percent[row * cells + col] > 50;
  let d = '';
  for (let row = 0; row < cells; row++) {
    for (let col = 0; col < cells; col++) {
      const x = (col * cell).toFixed(2);
      const y = (row * cell).toFixed(2);
      if (col > 0 && yes(row, col) !== yes(row, col - 1)) d += `M${x} ${y}v${cell.toFixed(2)}`;
      if (row > 0 && yes(row, col) !== yes(row - 1, col)) d += `M${x} ${y}h${cell.toFixed(2)}`;
    }
  }
  return d;
}

/** Variance of the points along a direction, as a share of their total variance. */
export function shareAlong(x: number[], y: number[], degrees: number): number {
  const n = x.length;
  const mx = x.reduce((a, b) => a + b, 0) / n;
  const my = y.reduce((a, b) => a + b, 0) / n;
  const c = Math.cos((degrees * Math.PI) / 180);
  const s = Math.sin((degrees * Math.PI) / 180);
  let along = 0;
  let total = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - mx;
    const dy = y[i] - my;
    along += (dx * c + dy * s) ** 2;
    total += dx * dx + dy * dy;
  }
  return along / total;
}
