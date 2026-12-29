import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors } from '@core/data';
import {
  BLOCK,
  effectiveBits,
  levelsWithin,
  maxAbs,
  quantize,
  roundTrip,
  scaleFor,
  type Drift,
  type Matrices,
} from './quant';

const DATA = new URL('../../../../public/data/m05_llms/l06_efficient_inference/', import.meta.url);
const text = (name: string) => readFileSync(new URL(name, DATA), 'utf8');
const read = <T>(name: string): T => JSON.parse(text(name)).data as T;

interface Check {
  hand: { weights: number[]; bits: number; codes: number[] };
  row: { matrix: string; bits: number; row_codes: number[]; block_codes: number[] };
}

const bytes = readFileSync(new URL('weights.bin', DATA));
const tensors = parseTensors(
  JSON.parse(text('weights.tensors.json')),
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer,
);
const check = read<Check>('check.json');

describe('the quantizer', () => {
  it('gives the codes of the example worked by hand on the page', () => {
    const { weights, bits, codes } = check.hand;
    const scale = scaleFor(maxAbs(weights), bits);
    expect(scale).toBeCloseTo(0.3);
    expect(quantize(weights, bits, scale).map((c) => c + 0)).toEqual(codes);
  });

  it('gives the codes Python computed for a real row, per row and per block', () => {
    const { bits, matrix, row_codes, block_codes } = check.row;
    const row = Array.from(tensors[matrix].data.slice(0, 768));
    const codes = quantize(row, bits, scaleFor(maxAbs(row), bits)).map((c) => c + 0);
    expect(codes).toEqual(row_codes);
    const blocks: number[] = [];
    for (let i = 0; i < row.length; i += BLOCK) {
      const block = row.slice(i, i + BLOCK);
      blocks.push(...quantize(block, bits, scaleFor(maxAbs(block), bits)).map((c) => c + 0));
    }
    expect(blocks).toEqual(block_codes);
  });

  it('never moves a weight by more than half a level', () => {
    const { matrices } = read<Matrices>('matrices.json');
    for (const { key, max_abs } of matrices) {
      const row = tensors[key].data.slice(0, 768);
      for (const scheme of ['tensor', 'row', 'block'] as const) {
        const { restored, grids } = roundTrip(row, 64, 4, scheme, max_abs);
        for (const g of grids)
          for (let i = g.from; i < g.to; i++)
            expect(Math.abs(restored[i] - row[i])).toBeLessThanOrEqual(g.scale / 2 + 1e-6);
      }
    }
  });

  it('draws only the levels in view', () => {
    const grid = { from: 0, to: 1, scale: 0.3, bits: 3 };
    expect(levelsWithin(grid, 1)).toHaveLength(7);
    expect(levelsWithin(grid, 0.4)).toHaveLength(3);
  });

  it('keeps embeddings at 8 bits in the mixed scheme only', () => {
    expect(effectiveBits(3, 'mixed', true, 8)).toBe(8);
    expect(effectiveBits(3, 'mixed', false, 8)).toBe(3);
    expect(effectiveBits(3, 'block', true, 8)).toBe(3);
  });
});

describe('claims the page makes about the export', () => {
  const drift = read<Drift>('drift.json');
  const at = (scheme: keyof Drift['settings'], bits: number) =>
    drift.settings[scheme][drift.bits.indexOf(bits)];
  const count = drift.prompts.find((p) => p.id === 'count')!;

  it('the mixed scheme counts to ten at 4 bits and stops making sense at 2', () => {
    const out = (bits: number) => count.quantized.mixed[drift.bits.indexOf(bits)].continuation;
    expect(out(4)).toBe(count.original.continuation);
    expect(out(2)).not.toContain('five');
    expect(at('mixed', 4).perplexity).toBeLessThan(30);
    expect(at('mixed', 2).perplexity).toBeGreaterThan(1000);
  });

  it('one scale per tensor is already lost at 6 bits', () => {
    expect(at('tensor', 6).perplexity).toBeGreaterThan(1000);
    expect(at('block', 6).perplexity).toBeLessThan(40);
  });
});
