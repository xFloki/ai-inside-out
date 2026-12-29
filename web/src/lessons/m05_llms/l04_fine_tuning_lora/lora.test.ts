import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { gapClosed, loraParamCount, lowRankUpdate, matVec, stopsFor, type LoraData } from './lora';

const FILE = new URL(
  '../../../../public/data/m05_llms/l04_fine_tuning_lora/lora.json',
  import.meta.url,
);
const data = JSON.parse(readFileSync(FILE, 'utf8')).data as LoraData;

describe('lora helpers', () => {
  it('match the small example that Python exported', () => {
    const small = data.small_example;
    const delta = lowRankUpdate(small.B, small.A);
    expect(delta).toEqual(small.delta);
    expect(matVec(small.A, small.x)).toEqual(small.Ax);
    expect(loraParamCount(4, 4, 1)).toBe(small.lora_params);
  });

  it('order the stops from fewest numbers trained to most', () => {
    for (const where of Object.keys(data.lora)) {
      const counts = stopsFor(data, where).map((s) => s.run.trainable_params);
      expect(counts).toEqual([...counts].sort((a, b) => a - b));
      expect(counts).toHaveLength(7);
    }
  });

  it('give the shares of the distance that the page quotes', () => {
    const share = (where: string, i: number) =>
      Math.round(100 * gapClosed(data.lora[where][i], data.base, data.full));
    expect([share('attention', 0), share('attention', 4)]).toEqual([78, 87]);
    expect([share('all', 0), share('all', 4)]).toEqual([87, 96]);
  });
});
