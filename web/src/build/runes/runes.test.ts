// Runs the exercise in real Python, and the measurements behind its sentences once more.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { RunRequest, RunResult } from '../python/python';
import { explainError } from '../teacher';
import { measure } from './measure';
import measured from './measured.json';
import { PASSES, fresh, look, share, shuffled, train, type Net } from './network';
import { FOES, Quest, ROUND } from './quest';
import { ALL, POINTS, even, hurried, lengthOf, pixels, practice, type Rune } from './rune';
import type { Notebook } from './notebook.svelte';
import { READY, runeSpells } from './runes';

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const page = practice(12);
const { steps, given, end } = runeSpells({ page, own: false } as unknown as Notebook);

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

  it('accepts other ways to write the same thing', () => {
    const others: [string, string][] = [
      ['1', swap('1', 'total += w * x', 'total = total + x * w')],
      ['2', swap('2', '-math.log(sure[rune])', 'math.log(1 / sure[rune])')],
      ['3', swap('3', 'miss[k] * out[k][j]', 'out[k][j] * miss[k]')],
      ['4', swap('4', 'net = learn', 'learn')],
      [
        '5',
        swap('5', '(x * size + right, y * size + down)', '[right + size * x, down + size * y]'),
      ],
    ];
    for (const [id, code] of others) expect(attempt(id, code), code).toMatchObject({ right: true });
  });

  it('recognizes the known mistakes', () => {
    const slips: [string, string, RegExp][] = [
      ['1', steps[0].starter, /not finished/],
      ['1', swap('1', 'w * x', 'w + x'), /Multiply them/],
      ['1', swap('1', 'w * x', 'w'), /never look at the drawing/],
      ['1', swap('1', 'w * x', 'x'), /never use the weights/],
      ['1', swap('1', '    return total', '        return total'), /first pair/],
      ['1', swap('1', '+= w', '= w'), /last pair/],
      ['1', swap('1', '+= w', '-= w'), /sign/],
      ['1', swap('1', 'return total', 'return'), /one number back/],
      ['2', steps[1].starter, /always 0/],
      ['2', swap('2', '-math', 'math'), /minus in front/],
      ['2', swap('2', '-math.log(sure[rune])', '1 - sure[rune]'), /stops at 1/],
      ['2', swap('2', '-math.log(sure[rune])', 'sure[rune]'), /chance itself/],
      ['2', swap('2', 'sure[rune])', 'max(sure))'), /highest chance/],
      ['2', swap('2', 'math.log(', 'math.log2('), /in bits/],
      ['2', swap('2', 'math.log(', 'math.log10('), /base 10/],
      ['3', steps[2].starter, /No hidden neuron/],
      ['3', swap('3', 'miss[k] * out[k][j]', 'miss[k]'), /cancel out/],
      ['3', swap('3', 'miss[k] * out[k][j]', 'out[k][j]'), /only the sum of the weights/],
      ['3', swap('3', 'miss[k] * out', 'miss[k] + out'), /only the sum of the weights/],
      ['3', swap('3', '+= miss', '-= miss'), /mistake larger/],
      ['3', swap('3', '    return total', '        return total'), /first rune/],
      ['3', swap('3', '+= miss', '= miss'), /last rune/],
      ['3', swap('3', 'RATE * miss[k])', 'miss[k])'), /no longer gives/],
      ['4', steps[3].starter, /same as before/],
      ['4', swap('4', '    return net', '        return net'), /one pass only/],
      ['4', swap('4', '    return net', '            return net'), /first drawing/],
      ['4', swap('4', ', rune)', ', 0)'), /its own rune/],
      ['4', swap('4', 'return net', 'return'), /network back/],
      ['5', steps[4].starter, /same as the original/],
      ['5', swap('5', ' + right, y * size + down', ', y * size'), /stays in the middle/],
      ['5', swap('5', 'x * size + right, y * size + down', 'x + right, y + down'), /same size/],
      [
        '5',
        swap('5', 'x * size + right, y * size + down', '(x + right) * size, (y + down) * size'),
        /move first/,
      ],
      ['5', swap('5', 'y * size + down', 'y'), /The x is right/],
      ['5', swap('5', 'x * size + right', 'x'), /The y is right/],
      ['5', swap('5', 'right, y * size + down', 'down, y * size + right'), /swapped/],
      ['5', swap('5', '(x * size + right, y * size + down)', 'x * size'), /as many points/],
    ];
    for (const [id, code, say] of slips) {
      const got = attempt(id, code);
      expect(got.right, code).toBe(false);
      expect(got.say, code).toMatch(say);
    }
  });

  it('sees and trains the same in Python as in TypeScript', () => {
    run({ pieces: steps.map((s) => [s.id, s.solution]), given });
    const drawings = shuffled(page);
    const mine = draw({
      fast: true,
      ask: {
        see: ['pixels', [[page[3][0]]]],
        net: ['train', [[fresh(), drawings, 4]]],
        read: ['readings', [[READY, page.map(([d]) => d)]]],
        varied: ['train_varied', [[fresh(), drawings, 2]]],
      },
    });
    const close = (a: unknown, b: unknown[]) =>
      (a as unknown[]).flat(3).forEach((v, i) => expect(v).toBeCloseTo(b.flat(3)[i] as number, 6));
    close(mine.see[0], pixels(page[3][0]));
    close(mine.net[0], train(fresh(), drawings, 4));
    close(
      mine.read[0],
      page.map(([d]) => look(READY, pixels(d))[1]),
    );
    expect((mine.varied[0] as Net)[0]).toHaveLength(16);
  });

  it('casts fire at everything while the neuron is unfinished', () => {
    run({ pieces: [['1', steps[0].starter]], given });
    const { a } = draw({ fast: true, ask: { a: ['readings', [[READY, [page[1][0]]]]] } });
    expect(a[0]).toEqual([[0.25, 0.25, 0.25, 0.25]]);
  });

  it('copies a program that runs on its own', () => {
    const program = `${end.setup}\n\n${steps.map((s) => s.solution).join('\n\n')}\n\nok = train_varied(new_net(), drawings, 1)\n`;
    const got = run({ pieces: [['0', program]], calls: ['len(ok[0])'], limit: 3_000_000 });
    expect(got.error).toBeNull();
    expect(got.calls['len(ok[0])']).toEqual({ value: 16 });
  });
});

describe('the game', () => {
  it('walks through a round of right spells', () => {
    const quest = new Quest(12, 5);
    const met = new Set<Rune>();
    for (let i = 0; i < 5000 && quest.phase !== 'over'; i++) {
      met.add(quest.foe);
      if (quest.load(quest.foe)) quest.cast();
      quest.tick(0.05);
    }
    expect(quest).toMatchObject({ phase: 'over', stopped: ROUND, hits: ROUND, bumps: 0 });
    expect(met.size).toBe(FOES.length);
  });

  it('says something about every wrong spell, and the foe stays', () => {
    for (const foe of ALL)
      for (const spell of ALL.filter((s) => s !== foe)) {
        const quest = new Quest(null, 1, foe);
        expect(quest.cast()).toBe(false); // Nothing drawn yet.
        quest.load(foe);
        quest.load(spell); // Drawing again replaces the rune.
        expect(quest.cast()).toBe(true);
        expect(quest.cast()).toBe(false);
        expect(quest.load(foe)).toBe(false);
        expect(quest.tick(1)).toMatch(/\w/);
        quest.tick(2);
        expect(quest).toMatchObject({ foe, phase: 'come', stopped: 0 });
      }
  });

  it('casts a rune on its own, a moment after it was read', () => {
    const quest = new Quest(null, 1, 0);
    quest.load(0);
    quest.tick(0.5);
    expect(quest).toMatchObject({ phase: 'come', loaded: 0, casts: 0 });
    quest.tick(0.3);
    expect(quest).toMatchObject({ phase: 'fly', loaded: null, spell: 0, casts: 1 });
  });

  it('lets a foe reach you, and sends it back', () => {
    const quest = new Quest(10, 1);
    let said = '';
    for (let i = 0; i < 101; i++) said ||= quest.tick(0.1) ?? '';
    expect(said).toMatch(/again/);
    expect(quest.bumps).toBe(1);
    expect(quest.far).toBeGreaterThan(0.4);
  });

  it('keeps a drawing as evenly spaced points', () => {
    const line = even([
      [0, 0],
      [1, 0],
      [1, 0],
      [1, 0.5],
    ]);
    expect(line).toHaveLength(POINTS);
    expect(line[0]).toEqual([0, 0]);
    expect(line.at(-1)![1]).toBeCloseTo(0.5);
    expect(lengthOf(line)).toBeGreaterThan(1.45);
  });
});

describe('the story', () => {
  it('goes as told with the borrowed page', () => {
    const net = train(fresh(), shuffled(page), PASSES);
    expect(share(net, page)).toBe(1);
    const strangers = Array.from({ length: 25 }, (_, i) => hurried(501 + i, 4)).flat();
    expect(share(net, strangers)).toBeLessThan(0.75);
    expect(share(READY, strangers)).toBeGreaterThan(0.95);
  });

  it('quotes measurements that still come out the same', () => {
    const { ready: _, ...rest } = measured;
    expect(measure()).toEqual(rest);
  }, 90_000);
});
