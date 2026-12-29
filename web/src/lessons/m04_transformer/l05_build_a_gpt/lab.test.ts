import { describe, expect, it } from 'vitest';
import { recentWindow } from './lab';

describe('recentWindow', () => {
  it('keeps the newest entries, with the looking character in the last cell', () => {
    expect(Array.from(recentWindow([1, 2, 3, 4, 5], 3))).toEqual([3, 4, 5]);
  });

  it('pads a short row with zeros on the left', () => {
    expect(Array.from(recentWindow([7, 8], 4))).toEqual([0, 0, 7, 8]);
  });
});
