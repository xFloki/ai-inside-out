/**
 * Pure helpers for the OrderSteps exercise: the order itself, and the geometry of a drag.
 *
 * An "order" is a list of step indices in display order: `[2, 0, 1]` shows step 2 first.
 * Steps are given in their correct order, so the solved order is `[0, 1, 2, …]`.
 */

/** A copy of `order` with the item at `from` moved to `to` (both clamped to the list). */
export function moveItem<T>(order: readonly T[], from: number, to: number): T[] {
  const next = [...order];
  const last = next.length - 1;
  if (last < 0) return next;
  const a = Math.min(last, Math.max(0, from));
  const b = Math.min(last, Math.max(0, to));
  if (a === b) return next;
  const [item] = next.splice(a, 1);
  next.splice(b, 0, item);
  return next;
}

/** True when every step sits in its correct position. */
export function isSolved(order: readonly number[]): boolean {
  return order.every((step, position) => step === position);
}

/** How many steps sit in their correct position. */
export function countInPlace(order: readonly number[]): number {
  return order.filter((step, position) => step === position).length;
}

/** Is `value` a list holding each of 0…n-1 exactly once? Used to accept a saved order. */
export function isPermutation(value: unknown, n: number): value is number[] {
  if (!Array.isArray(value) || value.length !== n) return false;
  const seen = new Set<number>();
  for (const v of value) {
    if (typeof v !== 'number' || !Number.isInteger(v) || v < 0 || v >= n || seen.has(v)) {
      return false;
    }
    seen.add(v);
  }
  return true;
}

/** Where a row sits before the drag starts, measured from the top of the list. */
export interface RowBox {
  top: number;
  height: number;
}

/** How far the dragged row may travel, so that it never leaves the list. */
export function clampDrag(rows: readonly RowBox[], from: number, dy: number): number {
  if (rows.length === 0) return 0;
  const first = rows[0];
  const last = rows[rows.length - 1];
  const min = first.top - rows[from].top;
  const max = last.top + last.height - rows[from].height - rows[from].top;
  return Math.min(max, Math.max(min, dy));
}

/**
 * The position the dragged row would take if it were dropped now: the number of other rows
 * whose middle lies above the middle of the dragged row.
 */
export function dropIndex(rows: readonly RowBox[], from: number, dy: number): number {
  const center = rows[from].top + rows[from].height / 2 + dy;
  let index = 0;
  rows.forEach((row, i) => {
    if (i !== from && row.top + row.height / 2 < center) index += 1;
  });
  return index;
}

/** How far row `index` moves out of the way while row `from` hovers over position `to`. */
export function shiftFor(rows: readonly RowBox[], index: number, from: number, to: number): number {
  if (index === from) return 0;
  const size = rows[from].height;
  if (from < to && index > from && index <= to) return -size;
  if (to < from && index >= to && index < from) return size;
  return 0;
}

/** The position row `index` would have if the dragged row were dropped at `to` now. */
export function positionDuringDrag(index: number, from: number, to: number): number {
  if (index === from) return to;
  if (from < to && index > from && index <= to) return index - 1;
  if (to < from && index >= to && index < from) return index + 1;
  return index;
}

/** Top of the gap the other rows leave open: where the dragged row will land. */
export function slotTop(rows: readonly RowBox[], from: number, to: number): number {
  if (to <= from) return rows[to].top;
  return rows[to].top + rows[to].height - rows[from].height;
}
