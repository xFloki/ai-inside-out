import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cellStates, LESSON, totals, type WritingData } from './writing';

const data = JSON.parse(readFileSync(`public/data/${LESSON}/writing.json`, 'utf8'))
  .data as WritingData;
const count = (states: string[], state: string) => states.filter((s) => s === state).length;

describe('the recorded text', () => {
  it('costs about one multiplication per weight and character with the cache', () => {
    for (const step of data.steps.slice(1)) {
      expect(step.withCache / data.weights).toBeGreaterThan(0.95);
      expect(step.withCache / data.weights).toBeLessThan(1.05);
    }
  });

  it('starts equal, passes ten times at character 16 and ends near 27 times', () => {
    expect(totals(data.steps, 1).ratio).toBe(1);
    expect(totals(data.steps, 15).ratio).toBeLessThan(10);
    expect(totals(data.steps, 16).ratio).toBeGreaterThan(10);
    expect(totals(data.steps, 48).ratio).toBeCloseTo(26.6, 1);
  });

  it('shows the picked character among the likeliest', () => {
    for (const step of data.steps) {
      expect(step.top.map((c) => c.text)).toContain(step.text);
    }
  });

  it('marks which characters are read', () => {
    const prompt = data.prompt.length;
    expect(count(cellStates(prompt, 48, 1, true), 'read')).toBe(7);
    expect(count(cellStates(prompt, 48, 20, true), 'read')).toBe(1);
    expect(count(cellStates(prompt, 48, 20, true), 'kept')).toBe(25);
    expect(count(cellStates(prompt, 48, 20, false), 'read')).toBe(26);
  });
});
