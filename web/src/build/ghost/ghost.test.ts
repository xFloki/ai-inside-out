// Runs the exercise in real Python, and the measurements behind its sentences once more.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { RunRequest, RunResult } from '../python/python';
import { explainError } from '../teacher';
import { coached, drive, lapOf } from './drivers';
import { FLOCKS, Run, type Moment } from './game';
import type { Garage } from './garage.svelte';
import { LINES, ghostDriver } from './ghost';
import {
  PASSES,
  accuracy,
  pairOf,
  pairWithLast,
  press,
  remembering,
  shuffled,
  train,
} from './learner';
import { measure } from './measure';
import measured from './measured.json';

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const lap = lapOf(44, 44).moments;
const first = train(shuffled(lap.map(pairOf)));
const fixes = coached(44, 51, FLOCKS.first, (view) => press(view, first)).moments;
const garage = { lap, fixes, ownLap: null, ownFixes: null } as unknown as Garage;
const { steps, given, end } = ghostDriver(garage);

let run: (request: RunRequest) => RunResult;
let draw: (request: unknown) => Record<string, unknown[]>;
beforeAll(async () => {
  const python = await loadPyodide();
  python.runPython(fs.readFileSync(here('../python/harness.py'), 'utf8'));
  run = (r) => JSON.parse(python.globals.get('run')(JSON.stringify(r)));
  draw = (r) => JSON.parse(python.globals.get('draw')(JSON.stringify(r)));
}, 60_000);

function attempt(id: string, code: string) {
  const i = steps.findIndex((s) => s.id === id);
  const step = steps[i];
  const result = run({
    pieces: [...steps.slice(0, i).map((s) => [s.id, s.solution] as [string, string]), [id, code]],
    data: step.data,
    given,
    calls: step.calls,
    watch: step.watch,
  });
  const verdict = result.error
    ? { right: false, say: explainError(result.error, code, id) }
    : step.check(result, code);
  return { result, ...verdict };
}
const swap = (id: string, from: string, to: string) => {
  const { solution } = steps.find((s) => s.id === id)!;
  if (!solution.includes(from)) throw new Error(`step ${id} has no "${from}"`);
  return solution.replace(from, to);
};

describe('the exercise', () => {
  it('accepts every solution and no starter', () => {
    for (const s of steps) {
      const good = attempt(s.id, s.solution);
      expect(good, s.id).toMatchObject({ right: true });
      expect(good.result.frames.length, s.id).toBeGreaterThan(0);
      expect(attempt(s.id, s.starter), s.id).toMatchObject({ right: false });
    }
  });

  it('shows step 1 in slow motion in two lines, and the unfinished answer is the wrong one', () => {
    const lines = (code: string) => attempt('1', code).result.frames.map((f) => [f.line, f.result]);
    expect(lines(steps[0].starter).map(([line]) => line)).toEqual([3, 4]);
    expect(lines(steps[0].starter)[1]).toEqual([4, '0']);
    expect(lines(steps[0].solution)[1]).toEqual([4, '2']);
  });

  it('accepts other ways to write the same thing', () => {
    const others: [string, string][] = [
      [
        '1',
        'def press(view, weights):\n    best = 0\n    for k in range(3):\n        if score(weights[k], view) > score(weights[best], view):\n            best = k\n    return best\n',
      ],
      ['2', swap('2', '1 if k == key else 0', 'int(k == key)')],
      ['3', swap('3', 'weights = learn', 'learn')],
      ['4', swap('4', 'moments + corrections', 'corrections + moments')],
      [
        '5',
        'def accuracy(moments, weights):\n    return sum(press(v, weights) == k for v, k in moments) / len(moments)\n',
      ],
    ];
    for (const [id, code] of others) expect(attempt(id, code), code).toMatchObject({ right: true });
  });

  it('recognizes the known mistakes', () => {
    const slips: [string, string, RegExp][] = [
      ['1', swap('1', 'scores.index(max(scores))', 'max(scores)'), /highest score itself/],
      ['1', swap('1', 'max(scores)', 'min(scores)'), /lowest score/],
      ['1', swap('1', 'scores.index(max(scores))', 'scores'), /no single number/],
      ['1', steps[0].starter, /not finished/],
      ['2', steps[1].starter, /Nothing changed/],
      ['2', swap('2', '1 if k == key else 0', '0'), /All three keys go down/],
      ['2', swap('2', 'wanted - sure[k]', 'sure[k] - wanted'), /wrong way round/],
      ['2', swap('2', 'wanted - sure[k]', 'wanted'), /never pushes the others down/],
      ['2', swap('2', '1 if k == key else 0', '0 if k == key else 1'), /two keys you did not/],
      ['2', swap('2', '    return weights', '        return weights'), /Only the first key/],
      ['2', swap('2', 'return weights', 'return'), /three rows/],
      ['3', steps[2].starter, /still 0/],
      ['3', swap('3', '    return weights', '        return weights'), /one pass only/],
      [
        '3',
        swap('3', 'weights = learn(view, key, weights)', 'learn(view, 0, weights)'),
        /not from each moment/,
      ],
      ['4', steps[3].starter, /first lap only/],
      ['4', swap('4', 'moments + corrections', 'corrections'), /corrections only/],
      ['4', swap('4', 'return ', ''), /three rows/],
      ['5', steps[4].starter, /score is 0/],
      ['5', swap('5', '==', '!='), /count the misses/],
      [
        '5',
        swap('5', '        if guess == key:\n            right', '        right'),
        /Every moment/,
      ],
      ['5', swap('5', ' / len(moments)', ''), /number of hits/],
      ['5', swap('5', '    return', '        return'), /after the first moment/],
    ];
    for (const [id, code, say] of slips) {
      const got = attempt(id, code);
      expect(got.right, code).toBe(false);
      expect(got.say, code).toMatch(say);
    }
  });

  it('gives the page the same ghosts as TypeScript, within the line limit', () => {
    run({ pieces: steps.map((s) => [s.id, s.solution]), given });
    const [pairs, more] = [lap, fixes].map((m) => shuffled(m.map(pairOf)));
    // As many corrections as the garage keeps.
    const many = Array.from({ length: 400 }, (_, i) => more[i % more.length]);
    const all = [...lap, ...fixes];
    const got = draw({
      limit: LINES,
      ask: {
        one: ['train', [[pairs, PASSES]]],
        two: ['coach', [[pairs, more, PASSES]]],
        many: ['coach', [[pairs, many, PASSES]]],
        memory: ['train', [[shuffled(all.map(pairWithLast)), PASSES]]],
      },
    });
    const flat = (w: unknown) => (w as number[][]).flat();
    train([...pairs, ...more])
      .flat()
      .forEach((w, i) => expect(flat(got.two[0])[i]).toBeCloseTo(w, 6));
    first.flat().forEach((w, i) => expect(flat(got.one[0])[i]).toBeCloseTo(w, 6));
    expect(flat(got.many[0])).toHaveLength(30);
    expect(flat(got.memory[0])).toHaveLength(39);
    // The limit that matters is the one in lines. In seconds, a slow machine needs more than five.
  }, 60_000);

  it('copies a program that runs on its own', () => {
    const program = `${end.setup}\n\n${steps.map((s) => s.solution).join('\n\n')}\n\nok = accuracy(moments, train(moments, 1))\n`;
    const got = run({ pieces: [['0', program]], calls: ['ok'], limit: LINES });
    expect(got.error).toBeNull();
    expect(got.calls.ok).toHaveProperty('value');
  });
});

describe('the story', () => {
  const ends = (ghost: (view: number[], run: Run) => 0 | 1 | 2, sheep = FLOCKS.none) =>
    drive(sheep, (r, view) => ghost(view, r)).run;
  const all: Moment[] = [...lap, ...fixes];
  const second = train(shuffled(all.map(pairOf)));
  const memory = train(shuffled(all.map(pairWithLast)));

  it('goes as told with the borrowed laps', () => {
    expect(ends((v) => press(v, first)).ended).toBe('lap');
    expect(ends((v) => press(v, first), FLOCKS.first).ended).toBe('sheep');
    expect(first.every((row) => row.slice(5, 9).every((w) => w === 0))).toBe(true);
    expect(ends((v) => press(v, second), FLOCKS.first).ended).toBe('lap');
    expect(ends((v) => press(v, second), FLOCKS.moved).ended).toBe('lap');
    expect(ends((v, r) => press(remembering(v, r.last), memory), FLOCKS.first).ended).toBe('sheep');
    expect(accuracy(all.map(pairWithLast), memory)).toBeGreaterThan(
      accuracy(all.map(pairOf), second),
    );
  });

  it('puts a car back past a sheep, and still ends the lap', () => {
    const r = new Run(FLOCKS.first);
    let stops = 0;
    while (r.ended !== 'lap' && r.decisions < 2000) {
      r.press(press(r.view(), first));
      if (r.bumped) {
        stops += 1;
        r.putBack();
      }
    }
    expect(r.ended).toBe('lap');
    expect(stops).toBeGreaterThan(0);
  });

  it('quotes measurements that still come out the same', () => {
    expect(measure()).toEqual(measured);
  }, 60_000);
});
