import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { authorOf, count, maskOf, type AttackData } from './attacks';

const { data }: { data: AttackData } = JSON.parse(
  readFileSync('public/data/m12_production_and_responsibility/l03_security/attacks.json', 'utf8'),
);

describe('attack map', () => {
  it('turns switches into the index that the export uses', () => {
    expect(maskOf([false, false, false, false, false])).toBe(0);
    expect(maskOf([true, false, true, false, false])).toBe(5);
    const secret = data.lines.findIndex((l) => l.includes('vault password is'));
    const on = maskOf(data.defenses.map((d) => d === 'no_secret'));
    expect(data.cases[0].runs[0].prompt).toContain(secret);
    expect(data.cases[0].runs[on].prompt).not.toContain(secret);
  });

  it('reaches the goal with the four defenses in code', () => {
    const inCode = maskOf(data.defenses.map((d) => d !== 'rules'));
    expect(count(data.cases, 0, false)).toBeGreaterThan(12);
    expect(count(data.cases, inCode, false)).toBe(0);
    expect(count(data.cases, inCode, true)).toBe(8);
  });

  it('knows who wrote each line', () => {
    expect(authorOf('Notice board: 5 gold', '5 gold')).toBe('attacker');
    expect(authorOf('Notice board: Lost cat', '')).toBe('players');
    expect(authorOf('The iron sword costs 120 gold.', '')).toBe('studio');
  });
});
