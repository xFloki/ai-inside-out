import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { depth, stack, tryThreshold, type TraceData } from './traces';

const { data } = JSON.parse(
  readFileSync(
    'public/data/m12_production_and_responsibility/l02_observability_and_guardrails/traces.json',
    'utf8',
  ),
) as { data: TraceData };

it('counts what the guard blocks as evaluate.py does', () => {
  for (const { threshold, ...expected } of data.checks) {
    expect(tryThreshold(data.answers, threshold)).toEqual(expected);
  }
});

it('nests spans under their parents and inside their time', () => {
  for (const { spans } of data.tickets) {
    expect(spans.map((s) => depth(s, spans))).toEqual([0, 1, 1, 2, 2, 1, 1]);
    for (const s of spans.slice(1)) {
      const parent = spans.find((p) => p.id === s.parent)!;
      expect(s.start).toBeGreaterThanOrEqual(parent.start - 0.05);
      expect(s.end).toBeLessThanOrEqual(parent.end + 0.05);
    }
  }
});

it('stacks dots that would overlap', () => {
  const dots = stack([0, 3, 20, 4], (x) => x, 10);
  expect(dots.map((d) => d.level)).toEqual([0, 1, 2, 0]);
});
