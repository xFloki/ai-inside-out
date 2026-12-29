import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  checkMask,
  hintFor,
  maskedSoftmax,
  pct,
  roomLeft,
  SCENE_STEPS,
  show,
  type Decoding,
  type Toy,
} from './decode';

const load = <T>(name: string): T => {
  const file = JSON.parse(
    readFileSync(`public/data/m06_working_with_llms/l02_structured_output/${name}.json`, 'utf8'),
  );
  return (file.data ?? file) as T;
};
const decoding = load<Decoding>('decoding');
const toy = load<Toy>('toy');

describe('recorded scenes', () => {
  it('have the number of steps the timelines are built for', () => {
    const lengths = Object.fromEntries(decoding.scenes.map((s) => [s.id, s.steps.length]));
    expect(lengths).toEqual(SCENE_STEPS);
  });

  it('spell the constrained answer, always with an allowed token', () => {
    for (const scene of decoding.scenes) {
      expect(scene.steps.map((s) => s.picked).join('')).toBe(scene.constrained);
      for (const step of scene.steps) {
        const row = step.rows.find((r) => r.token === step.picked)!;
        expect(row.ok).toBe(true);
        expect(row.after).toBe(Math.max(...step.rows.map((r) => r.after)));
        expect(step.rows.filter((r) => !r.ok).every((r) => r.after === 0)).toBe(true);
      }
    }
  });

  it('are overruled as often as the page says', () => {
    const count = (id: string) =>
      decoding.scenes.find((s) => s.id === id)!.steps.filter((s) => s.rank > 1).length;
    expect([count('country'), count('charged'), count('untold')]).toEqual([2, 1, 12]);
  });

  it('run out of room for " country"', () => {
    const scene = decoding.scenes.find((s) => s.id === 'country')!;
    const index = scene.steps.findIndex((s) => s.picked === ' país');
    const before = scene.steps
      .slice(0, index)
      .map((s) => s.picked)
      .join('');
    const room = roomLeft(before)!;
    expect(room).toBe(6);
    expect(' country'.length).toBeGreaterThan(room);
    expect(' país'.length).toBeLessThanOrEqual(room);
  });
});

describe('masked softmax', () => {
  it('matches the numbers of constrain.py', () => {
    const all = toy.vocab.map(() => true);
    const free = maskedSoftmax(toy.steps[0].logits, all);
    expect(free[toy.vocab.indexOf('Sure')]).toBeCloseTo(0.62, 3);
    expect(free[toy.vocab.indexOf('{')]).toBeCloseTo(0.228, 3);
    const choice = toy.steps.at(-2)!;
    const kept = maskedSoftmax(
      choice.logits,
      toy.vocab.map((_, i) => choice.allowed.includes(i)),
    );
    expect(kept[toy.vocab.indexOf('true')]).toBeCloseTo(0.622, 3);
    expect(kept.reduce((a, b) => a + b, 0)).toBeCloseTo(1);
  });

  it('gives zeros when nothing is allowed', () => {
    expect(maskedSoftmax([1, 2], [false, false])).toEqual([0, 0]);
  });
});

describe('text helpers', () => {
  it('draws spaces and rounds honestly', () => {
    expect(show(' "\n')).toBe('·"↵');
    expect(pct(0.0001)).toBe('<0.1%');
    expect(pct(1)).toBe('100%');
    expect(pct(0)).toBe('0%');
    expect(roomLeft('{"queue": "bill')).toBeNull();
  });
});

describe('be the mask', () => {
  const space = toy.steps[4];
  const yes = toy.vocab.indexOf(' yes');

  it('accepts exactly the mask of the grammar', () => {
    for (const step of toy.steps) {
      const mine = toy.vocab.map((_, i) => step.allowed.includes(i));
      const check = checkMask(mine, step.allowed);
      expect(hintFor(check, toy.vocab, step.next_chars)).toBeNull();
    }
  });

  it('explains a token that starts well and one that was struck by mistake', () => {
    const loose = toy.vocab.map((_, i) => space.allowed.includes(i) || i === yes);
    expect(hintFor(checkMask(loose, space.allowed), toy.vocab, space.next_chars)).toContain(
      'starts well',
    );
    const none = toy.vocab.map(() => false);
    expect(hintFor(checkMask(none, space.allowed), toy.vocab, space.next_chars)).toContain(
      'would fit',
    );
  });
});
