/** The exported files, read from disk. For the tests only. */
import { readFileSync } from 'node:fs';
import type { Reply, Start } from './blacksmith';

const read = (name: string) =>
  JSON.parse(
    readFileSync(`public/data/m10_reinforcement_learning/l04_write_a_reward/${name}.json`, 'utf8'),
  ).data;

interface Check {
  beta: number;
  lr: number;
  updates: { replies: (Reply & { good: boolean })[]; rewards: number[]; advantages: number[] }[];
  after: { last: number[][]; customer: number[][]; place: number[][] };
  lines: { code: string; values: number[] }[];
}

export const start: Start = read('start');
export const check: Check = read('check');
