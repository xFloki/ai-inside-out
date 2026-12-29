import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { settlesAt, visiblePositions, type LensData, type ProbeData, type SaeData } from './lens';

const DATA = new URL('../../../../public/data/m05_llms/l08_interpretability/', import.meta.url);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;
const lens = read<LensData>('lens.json');
const last = (id: string) => {
  const s = lens.sentences.find((x) => x.id === id)!;
  const p = s.tokens.length - 1;
  return {
    top: s.top_tokens.map((layer) => layer[p][0]),
    prob: s.top_probs.map((layer) => layer[p][0]),
    settles: s.first_layer[p],
  };
};

describe('helpers', () => {
  it('finds where the answer settles, as Python did', () => {
    expect(settlesAt([5, 0, 3, 0, 0])).toBe(3);
    expect(settlesAt([0, 0])).toBe(0);
    for (const s of lens.sentences)
      s.tokens.forEach((_, p) =>
        expect(settlesAt(s.answer_rank.map((r) => r[p]))).toBe(s.first_layer[p]),
      );
  });

  it('keeps the last positions when few columns fit', () => {
    expect(visiblePositions(10, 4)).toEqual([6, 7, 8, 9]);
    expect(visiblePositions(4, 20)).toEqual([1, 2, 3]);
  });
});

describe('claims the page makes', () => {
  it('George, then Bush, then Washington', () => {
    const { top, prob, settles } = last('george');
    expect(top.slice(0, 5)).toEqual(Array(5).fill(' George'));
    expect(top.slice(5, 11)).toEqual(Array(6).fill(' Bush'));
    expect(top.slice(11)).toEqual([' Washington', ' Washington']);
    expect(prob[11]).toBeCloseTo(0.84, 1);
    expect(prob[12]).toBeCloseTo(0.45, 1);
    expect(settles).toBe(11);
  });

  it('Mary appears only at block 10', () => {
    const { top, settles } = last('mary');
    expect(settles).toBe(10);
    expect(top[9]).toBe(' them');
  });

  it('the quotation settles first of the six', () => {
    const depths = lens.sentences.map((s) => s.first_layer.at(-1)!);
    expect(Math.min(...depths)).toBe(last('hamlet').settles);
    expect(depths.filter((d) => d === last('hamlet').settles)).toHaveLength(1);
  });

  it('the probe finds the subject from block 3 on and the control finds nothing', () => {
    const { real, control } = read<ProbeData>('probe.json');
    expect(real[0]).toBe(0.5);
    expect(Math.min(...real.slice(3))).toBe(0.98);
    expect(Math.max(...control)).toBeLessThan(0.6);
  });

  it('swapping block 10 breaks the answer, swapping block 9 does not', () => {
    const { original, patched, patched_other } = read<{
      original: number;
      patched: number[];
      patched_other: number[];
    }>('patch.json');
    expect(patched_other[9]).toBeCloseTo(0.22, 2);
    expect(original).toBeCloseTo(0.68, 2);
    expect(patched[9]).toBeCloseTo(0.185, 3); // 18% before rounding to three digits
    expect(patched[8]).toBeCloseTo(0.66, 2);
  });

  it('the dictionary explains 85% with about 20 features per token', () => {
    const { report, held_out } = read<SaeData>('sae.json');
    expect(held_out.variance_explained).toBeCloseTo(0.71, 2);
    expect(report.variance_explained).toBeCloseTo(0.85, 2);
    expect(Math.round(report.active_per_token)).toBe(20);
  });
});
