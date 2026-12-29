import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import { buildPrompt, variantKey, type Grid, type LabelOrder, type Parts } from './grid';

const read = <T>(name: string): T =>
  unwrapData<T>(
    JSON.parse(
      readFileSync(
        new URL(
          `../../../../public/data/m06_working_with_llms/l01_prompting/${name}.json`,
          import.meta.url,
        ),
        'utf8',
      ),
    ),
  ).data;
const grid = read<Grid>('grid');

const partsOf = (key: string): Parts => {
  const on = new Set(key.split('+'));
  return {
    role: on.has('role'),
    instruction: on.has('instruction'),
    definitions: on.has('definitions'),
    examples: on.has('examples'),
    format: on.has('format'),
  };
};

describe('the prompt builder', () => {
  it('writes the same prompt as prompts.py for all 32 variants', () => {
    expect(Object.keys(grid.variants)).toHaveLength(32);
    for (const [key, variant] of Object.entries(grid.variants)) {
      const parts = partsOf(key);
      expect(variantKey(parts)).toBe(key);
      const blocks = buildPrompt(grid, parts, grid.tickets[0].text);
      const join = (role: string) =>
        blocks
          .filter((b) => b.role === role)
          .map((b) => b.text)
          .join('\n\n');
      for (const message of variant.prompt) expect(join(message.role)).toBe(message.content);
      expect(variant.prompt.some((m) => m.role === 'system')).toBe(parts.role);
    }
  });
});

describe('the recorded data', () => {
  it('has a verdict for every message and scores that add up', () => {
    for (const variant of Object.values(grid.variants)) {
      expect(variant.rows).toHaveLength(grid.tickets.length);
      expect(variant.rows.filter((r) => r.verdict === 'correct')).toHaveLength(variant.correct);
      expect(variant.rows.filter((r) => r.verdict !== 'unusable')).toHaveLength(variant.usable);
    }
  });

  it('counts 40 answers for every order of the queue names', () => {
    const { orders, total } = read<LabelOrder>('label_order');
    expect(orders).toHaveLength(4);
    for (const order of orders) {
      expect(Object.values(order.answers).reduce((a, b) => a + b, 0)).toBe(total);
    }
  });
});
