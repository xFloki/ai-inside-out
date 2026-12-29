import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { gridOf, indexText, shapeText, workText, type Idiom } from './idioms';

const file = new URL(
  '../../../../public/data/m00_start_here/l03_python_for_java/idioms.json',
  import.meta.url,
);
const data = JSON.parse(readFileSync(file, 'utf8')).data as { one: Idiom[]; two: Idiom[] };
const all = [...data.one, ...data.two];
const find = (name: string) => all.find((i) => i.name === name)!;

describe('idioms', () => {
  it('writes shapes and indexes as Python does', () => {
    expect(shapeText([3])).toBe('(3,)');
    expect(shapeText([3, 4])).toBe('(3, 4)');
    expect(gridOf([3])).toEqual([1, 3]);
    expect(indexText([3, 4], 6)).toBe('[1, 2]');
  });

  it('spells out how an entry is made', () => {
    expect(workText(find('column'), 2)).toBe('x[2, 1] = 9');
    expect(workText(find('sum_axis1'), 1)).toBe('4 + 5 + 6 + 7 = 22');
    expect(workText(find('add_column'), 5)).toBe('5 + 200 = 205');
    expect(workText(find('matmul'), 1)).toBe('1 × 20 + 2 × 40 = 100');
  });

  it('gets the exported result from the exported sources, for every entry', () => {
    for (const idiom of all) {
      for (let e = 0; e < (idiom.output?.values.length ?? 0); e++) {
        const [a, b] = idiom.sources![e].map((ps, w) => ps.map((p) => idiom.inputs[w].values[p]));
        const sum = (v: number[]) => v.reduce((s, x) => s + x, 0);
        const made =
          idiom.how === 'pick' || idiom.how === 'sum'
            ? sum(a)
            : idiom.how === 'add'
              ? a[0] + b[0]
              : sum(a.map((v, i) => v * b[i]));
        expect(made, `${idiom.code} entry ${e}`).toBe(idiom.output!.values[e]);
      }
    }
  });
});
