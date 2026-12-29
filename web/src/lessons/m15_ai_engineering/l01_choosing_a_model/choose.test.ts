import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cascade, cascadeRows, choose, cutoff, mistakes, type Models } from './choose';

const read = (name: string) =>
  JSON.parse(
    readFileSync(
      new URL(
        `../../../../public/data/m15_ai_engineering/l01_choosing_a_model/${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  ).data;
const data = read('models') as Models;
const curve = read('cascade');
const ANYONE = { maxMemoryMb: Infinity, large: false };

describe('choosing a model, against the Python export', () => {
  it('picks the same model at every bar', () => {
    for (const set of ['plain', 'mixed'] as const) {
      const picks = data.picks[set].map(
        (_, bar) => choose(data.models, { set, bar, ...ANYONE })?.name ?? null,
      );
      expect(picks).toEqual(data.picks[set]);
    }
  });

  it('respects memory and license', () => {
    const memory = data.models.map((m) => m.memory_mb).sort((a, b) => a - b)[0];
    const only = choose(data.models, { set: 'plain', bar: 0, maxMemoryMb: memory, large: false });
    expect(only?.memory_mb).toBe(memory);
    const pick = choose(data.models, { set: 'plain', bar: 0, maxMemoryMb: Infinity, large: true });
    expect(pick?.limited).toBe(false);
  });

  it('lists as many mistakes as are missing from the score', () => {
    for (const model of data.models)
      expect(mistakes(data, model, 'mixed').length).toBe(40 - model.sets.mixed.right);
  });

  it('hands over like the Python cascade for every number of messages', () => {
    const large = data.models.find((m) => m.id === curve.large)!;
    for (const id of curve.small) {
      const small = data.models.find((m) => m.id === id)!;
      const rows = cascadeRows(data, small, large, 'mixed');
      for (const step of curve.curves[id]) {
        const found = cascade(small, large, 'mixed', rows, step.handed);
        expect([found.handed, found.right]).toEqual([step.handed, step.right]);
        expect(Math.abs(found.ms - step.ms)).toBeLessThanOrEqual(0.51);
      }
    }
  });

  it('shows a cutoff that hands over exactly the messages it says', () => {
    expect(cutoff(0.42, 0.65)).toBe('65%');
    expect(cutoff(0.999948, 0.999994)).toBe('99.999%');
    for (const id of curve.small) {
      const small = data.models.find((m) => m.id === id)!;
      const sure = [...small.sets.mixed.confidence].sort((a, b) => a - b);
      for (let handed = 1; handed < 40; handed++) {
        const shown = cutoff(sure[handed - 1], sure[handed]);
        if (shown !== 'a tie')
          expect(sure.filter((p) => p * 100 < parseFloat(shown)).length).toBe(handed);
      }
    }
  });
});
