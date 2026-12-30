import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { nightBill, underCap, type PriceData, type TaskData } from './budget';

const DATA = 'public/data/m15_ai_engineering/l05_calls_that_hold';
const read = (name: string) => JSON.parse(readFileSync(`${DATA}/${name}.json`, 'utf8')).data;
const tasks = read('tasks') as TaskData;
const prices = read('prices') as PriceData;

describe('the same numbers as budget.py', () => {
  it.each(tasks.caps)('a cap of $cents cents', (row) => {
    const result = underCap(tasks, row.cents / 100);
    // The export keeps five digits, so a hundredth of a cent is as close as it can be checked.
    expect(result.spent).toBeCloseTo(row.spent, 4);
    expect(result.stopped).toBe(row.stopped);
    expect(result.right).toBe(row.right);
    for (const run of result.runs) expect(run.spent).toBeLessThanOrEqual(row.cents / 100);
  });

  it.each(prices.bills)('$model, batch $batch, cache $cache', ({ model, batch, cache, total }) => {
    expect(nightBill(prices, model, batch, cache).total).toBeCloseTo(total, 4);
  });
});
