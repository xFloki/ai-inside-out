import { describe, expect, it } from 'vitest';
import { resend } from './resend';

describe('resend', () => {
  it('matches the worked example on the page', () => {
    const r = resend(3, 500, 300);
    expect(r.prompts).toEqual([500, 800, 1100]);
    expect(r.sent).toBe(2400);
    expect(r.written).toBe(1100);
  });

  it('follows the closed form F n + r n (n - 1) / 2', () => {
    for (const n of [1, 2, 7, 20]) {
      expect(resend(n, 500, 300).sent).toBe(500 * n + (300 * n * (n - 1)) / 2);
    }
    expect(resend(20, 500, 300).sent).toBe(67_000);
    expect(resend(40, 500, 300).sent).toBe(254_000);
  });
});
