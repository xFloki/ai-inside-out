import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { momentsFor, originOf, stepsOf, toLines, visibleCount, type Streams } from './stream';

const FILE = new URL(
  '../../../../public/data/m05_llms/l03_base_to_chat/streams.json',
  import.meta.url,
);
const data = JSON.parse(readFileSync(FILE, 'utf8')).data as Streams;
const variants = [data.variants.system, data.variants.no_system];

describe('the scene of the token stream', () => {
  it('only ever adds tokens, and ends with the whole stream', () => {
    for (const variant of variants) {
      const moments = momentsFor([0, 1].map((turn) => stepsOf(variant, turn).length));
      for (const { tokens } of Object.values(variant.streams)) {
        const counts = moments.map((m) => visibleCount(tokens, 2, m));
        expect(counts).toEqual([...counts].sort((a, b) => a - b));
        expect(counts[counts.length - 1]).toBe(tokens.length);
      }
    }
  });

  it('shows exactly the tokens the model generated, one per step', () => {
    const variant = data.variants.system;
    const { tokens } = variant.streams.smollm2;
    const steps = stepsOf(variant, 0);
    const moments = momentsFor([steps.length, stepsOf(variant, 1).length]);
    steps.forEach((step, k) => {
      const moment = moments.find((m) => m.kind === 'reply' && m.turn === 0 && m.k === k + 1)!;
      expect(tokens[visibleCount(tokens, 2, moment) - 1].id).toBe(step.id);
    });
  });

  it('starts empty without a system prompt, unless the template adds one', () => {
    const { streams } = data.variants.no_system;
    expect(visibleCount(streams.qwen3.tokens, 2, { kind: 'system' })).toBe(0);
    expect(visibleCount(streams.smollm2.tokens, 2, { kind: 'system' })).toBeGreaterThan(0);
  });

  it('keeps every token when it splits the stream into lines', () => {
    const { tokens } = data.variants.system.streams.smollm2;
    expect(
      toLines(tokens)
        .flat()
        .map((x) => x.token),
    ).toEqual(tokens);
    expect(tokens.filter((t) => originOf(t) === 'model')).toHaveLength(16);
  });
});
