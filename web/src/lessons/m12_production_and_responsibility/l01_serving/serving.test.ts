import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  dollarsPerMillion,
  makeRequests,
  serve,
  summarize,
  type Policy,
  type ServingData,
} from './serving';

const { data } = JSON.parse(
  readFileSync('public/data/m12_production_and_responsibility/l01_serving/serving.json', 'utf8'),
) as { data: ServingData };

describe('the simulator matches the Python one', () => {
  for (const c of data.cases) {
    for (const policy of ['static', 'continuous'] as Policy[]) {
      it(`${policy}, ${c.per_second} per second, ${c.slots} slots`, () => {
        const requests = makeRequests(data.requests, c.per_second);
        serve(data.measured, requests, c.slots, policy);
        expect(requests.map((r) => r.slot)).toEqual(c[policy].slot);
        // The export keeps five significant digits, so a time near 40,000 ms is off by half a millisecond.
        requests.forEach((r, i) => expect(Math.abs(r.end - c[policy].end[i])).toBeLessThan(0.6));
        const mine = summarize(requests, c.slots);
        for (const [key, value] of Object.entries(c[policy].summary)) {
          expect(mine[key as keyof typeof mine] / value).toBeCloseTo(1, 3);
        }
      });
    }
  }
});

it('computes the cost worked out by hand on the page', () => {
  expect(dollarsPerMillion(data.measured, 0.2, 1)).toBeCloseTo(1.63, 2);
  expect(dollarsPerMillion(data.measured, 0.2, 8)).toBeCloseTo(0.41, 2);
});
