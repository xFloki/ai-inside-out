import { describe, expect, it } from 'vitest';
import {
  clampDrag,
  countInPlace,
  dropIndex,
  isPermutation,
  isSolved,
  moveItem,
  positionDuringDrag,
  shiftFor,
  slotTop,
  type RowBox,
} from './order';
import { shuffledOrder } from './questions';

describe('moveItem', () => {
  it('moves an item down and up without touching the input', () => {
    const order = [0, 1, 2, 3];
    expect(moveItem(order, 0, 2)).toEqual([1, 2, 0, 3]);
    expect(moveItem(order, 3, 1)).toEqual([0, 3, 1, 2]);
    expect(order).toEqual([0, 1, 2, 3]);
  });

  it('clamps positions outside the list and keeps a no-op a no-op', () => {
    expect(moveItem([0, 1, 2], 0, 9)).toEqual([1, 2, 0]);
    expect(moveItem([0, 1, 2], 2, -4)).toEqual([2, 0, 1]);
    expect(moveItem([0, 1, 2], 1, 1)).toEqual([0, 1, 2]);
    expect(moveItem([], 0, 1)).toEqual([]);
  });
});

describe('isSolved and countInPlace', () => {
  it('reads the identity as solved', () => {
    expect(isSolved([0, 1, 2, 3])).toBe(true);
    expect(isSolved([0, 2, 1, 3])).toBe(false);
    expect(countInPlace([0, 2, 1, 3])).toBe(2);
    expect(countInPlace([1, 2, 3, 0])).toBe(0);
  });

  it('never starts solved: the shuffle of an exercise is not the identity', () => {
    for (const seed of ['training-loop', 'a', 'attention-steps', 'rag-pipeline']) {
      for (const n of [2, 3, 4, 5, 6]) {
        const order = shuffledOrder(n, seed);
        expect(isPermutation(order, n)).toBe(true);
        expect(isSolved(order)).toBe(false);
      }
    }
  });
});

describe('isPermutation', () => {
  it('accepts each index exactly once', () => {
    expect(isPermutation([2, 0, 1], 3)).toBe(true);
  });

  it('rejects anything else that could come out of storage', () => {
    expect(isPermutation([0, 1], 3)).toBe(false);
    expect(isPermutation([0, 0, 1], 3)).toBe(false);
    expect(isPermutation([0, 1, 3], 3)).toBe(false);
    expect(isPermutation([0, 1, 1.5], 3)).toBe(false);
    expect(isPermutation(['0', '1', '2'], 3)).toBe(false);
    expect(isPermutation(null, 3)).toBe(false);
    expect(isPermutation({ length: 3 }, 3)).toBe(false);
  });
});

describe('drag geometry', () => {
  // Three rows of different heights, stacked without gaps.
  const rows: RowBox[] = [
    { top: 0, height: 50 },
    { top: 50, height: 80 },
    { top: 130, height: 50 },
  ];

  it('keeps the dragged row inside the list', () => {
    expect(clampDrag(rows, 0, -40)).toBe(0);
    expect(clampDrag(rows, 0, 500)).toBe(130);
    expect(clampDrag(rows, 2, -500)).toBe(-130);
    expect(clampDrag(rows, 1, 20)).toBe(20);
    expect(clampDrag([], 0, 20)).toBe(0);
  });

  it('finds the drop position from the middle of the dragged row', () => {
    expect(dropIndex(rows, 0, 0)).toBe(0);
    expect(dropIndex(rows, 0, 60)).toBe(0); // middle at 85, row 1's middle is 90
    expect(dropIndex(rows, 0, 70)).toBe(1);
    expect(dropIndex(rows, 0, 131)).toBe(2);
    expect(dropIndex(rows, 2, -70)).toBe(1); // middle at 85, above row 1's middle
    expect(dropIndex(rows, 2, -131)).toBe(0);
  });

  it('shifts the rows in between by the height of the dragged row', () => {
    expect([0, 1, 2].map((i) => shiftFor(rows, i, 0, 2))).toEqual([0, -50, -50]);
    expect([0, 1, 2].map((i) => shiftFor(rows, i, 2, 0))).toEqual([50, 50, 0]);
    expect([0, 1, 2].map((i) => shiftFor(rows, i, 1, 1))).toEqual([0, 0, 0]);
  });

  it('puts the gap where the dragged row lands', () => {
    expect(slotTop(rows, 0, 0)).toBe(0);
    expect(slotTop(rows, 0, 1)).toBe(80); // row 1 has moved up by 50, the gap follows it
    expect(slotTop(rows, 0, 2)).toBe(130);
    expect(slotTop(rows, 2, 0)).toBe(0);
    expect(slotTop(rows, 1, 2)).toBe(100);
  });

  it('numbers the rows as they would be after the drop', () => {
    for (let from = 0; from < 4; from++) {
      for (let to = 0; to < 4; to++) {
        const after = moveItem([0, 1, 2, 3], from, to);
        expect([0, 1, 2, 3].map((i) => positionDuringDrag(i, from, to))).toEqual(
          [0, 1, 2, 3].map((i) => after.indexOf(i)),
        );
      }
    }
  });

  it('agrees with moveItem: the gap is where the row sits after the drop', () => {
    for (let from = 0; from < rows.length; from++) {
      for (let to = 0; to < rows.length; to++) {
        const after = moveItem([0, 1, 2], from, to);
        let top = 0;
        for (const row of after) {
          if (row === from) break;
          top += rows[row].height;
        }
        expect(slotTop(rows, from, to)).toBe(top);
      }
    }
  });
});
