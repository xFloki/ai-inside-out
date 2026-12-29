import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  milestoneAt,
  moduleNumber,
  moduleOf,
  ringPath,
  RING_KIND,
  staggerOffsets,
  type Field,
} from './field';

// The data Python exported for this lesson (web/public/data/m00_start_here/l01_map_of_ai/).
const field: Field = JSON.parse(
  readFileSync(
    new URL('../../../../public/data/m00_start_here/l01_map_of_ai/field.json', import.meta.url),
    'utf8',
  ),
).data;

describe('the exported map has what the pieces expect', () => {
  it('rings nest and each has a color', () => {
    expect(field.rings.map((ring) => ring.id)).toEqual(['ai', 'ml', 'dl', 'genai']);
    expect(ringPath(field.rings, 'genai')).toEqual(['ai', 'ml', 'dl', 'genai']);
    expect(ringPath(field.rings, 'ai')).toEqual(['ai']);
    for (const ring of field.rings) expect(RING_KIND[ring.id]).toBeTruthy();
  });

  it('every linked module and lesson has a title', () => {
    for (const ring of field.rings)
      for (const id of ring.modules) expect(field.module_titles[id]).toBeTruthy();
    const lessons = [
      ...field.landmarks.map((l) => l.lesson),
      ...field.milestones.flatMap((m) => m.lessons),
    ].filter((id): id is string => id !== null);
    for (const id of lessons) {
      expect(field.lesson_titles[id]).toBeTruthy();
      expect(field.module_titles[moduleOf(id)]).toBeTruthy();
    }
  });

  it('milestones are in order', () => {
    const years = field.milestones.map((m) => m.year);
    expect(years).toEqual([...years].sort((a, b) => a - b));
  });
});

describe('helpers', () => {
  it('reads module ids', () => {
    expect(moduleOf('m04_transformer/l02_self_attention')).toBe('m04_transformer');
    expect(moduleNumber('m04_transformer')).toBe(4);
    expect(moduleNumber('m10_reinforcement_learning')).toBe(10);
  });
});

describe('timeline helpers', () => {
  it('shows the milestone a step is heading to', () => {
    expect(milestoneAt(0, 20)).toBe(0);
    expect(milestoneAt(0.01, 20)).toBe(1);
    expect(milestoneAt(1, 20)).toBe(1);
    expect(milestoneAt(18.5, 20)).toBe(19);
    expect(milestoneAt(20, 20)).toBe(19);
  });

  it('staggers only marks that are close together in the same lane', () => {
    const offsets = staggerOffsets([0, 50, 53, 56, 58], ['a', 'a', 'a', 'a', 'b'], 9, 6);
    expect(offsets).toEqual([0, -6, 6, -6, 0]);
  });

  it('walks a run through more levels when asked', () => {
    const xs = [0, 4, 8, 12, 16];
    const lanes = xs.map(() => 'a');
    expect(staggerOffsets(xs, lanes, 9, 5, [-1, 1, -3, 3])).toEqual([-5, 5, -15, 15, -5]);
  });
});
