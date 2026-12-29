// Runs every `WriteCode` exercise of the lessons in the Python the page uses.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { Grade, WriteSpec } from '@kit/exercises/write-code';
import { explainError } from './teacher';

const files = import.meta.glob<Record<string, WriteSpec>>('../lessons/*/*/write.ts', {
  eager: true,
});
const specs = Object.entries(files).flatMap(([file, all]) =>
  Object.values(all).map((spec) => ({ name: `${file.split('/').slice(2, 4).join('/')}`, spec })),
);

let grade: (spec: WriteSpec, code: string) => Grade;
beforeAll(async () => {
  const python = await loadPyodide();
  const harness = fileURLToPath(new URL('./python/harness.py', import.meta.url));
  python.runPython(fs.readFileSync(harness, 'utf8'));
  grade = (spec, code) =>
    JSON.parse(
      python.globals.get('grade')(
        JSON.stringify({
          ...spec,
          code,
          mistakes: spec.mistakes.map((m) => m.code),
          after: spec.after?.code,
        }),
      ),
    );
}, 60_000);

const find = (id: string) => specs.find(({ spec }) => spec.id === id)!.spec;

describe.each(specs)('$name', ({ spec }) => {
  it('accepts its solution, and shows what the function is good for', () => {
    const got = grade(spec, spec.solution);
    expect(got.error).toBeNull();
    expect(got.ok).toBe(true);
    if (spec.after) expect(got.after).toBeTruthy();
    // Tables keep their columns on a phone. Lines of text may be longer: they wrap.
    for (const line of got.after?.split('\n') ?? [])
      if (/\S {2,}\S/.test(line)) expect(line.length, line).toBeLessThanOrEqual(38);
    if (process.env.SHOW) console.log(spec.id, got.cases, `\n${got.after}`);
  });

  it('starts from code that runs and is not right', () => {
    const got = grade(spec, spec.starter);
    expect(got.error).toBeNull();
    expect(got.ok).toBe(false);
  });

  it('recognizes each of its mistakes as that one', () => {
    spec.mistakes.forEach(({ code }, i) => {
      const got = grade(spec, code);
      expect(got.error, code).toBeNull();
      expect(got.ok, code).toBe(false);
      expect(got.mistake, code).toBe(i);
    });
  });

  it('has hints, and lines that fit beside the text', () => {
    expect(spec.hints.length).toBeGreaterThan(0);
    for (const part of [spec.given ?? '', spec.starter, spec.solution])
      for (const line of part.split('\n')) expect(line.length, line).toBeLessThanOrEqual(68);
  });
});

describe('grade', () => {
  it('has an id for each exercise', () => {
    const ids = specs.map(({ spec }) => spec.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('points at the line of an error, also when it happens inside a call', () => {
    const spec = find('m03-l01-write-merge');
    const broken = grade(spec, 'def merge(tokens, pair)\n    return tokens');
    expect(broken.error).toMatchObject({ type: 'SyntaxError', step: '1', line: 1 });
    const code =
      'def merge(tokens, pair):\n    out = []\n    for i in range(len(tokens)):\n        out.append(tokens[i] + tokens[i + 1])\n    return out';
    const late = grade(spec, code);
    expect(late.error).toMatchObject({ type: 'IndexError', step: '1', line: 4 });
    expect(explainError(late.error!, code, '1')).toMatch(/does not exist in the list/);
  });

  it('stops a loop that never ends', () => {
    const got = grade(
      find('m03-l01-write-merge'),
      'def merge(tokens, pair):\n    i = 0\n    while i < len(tokens):\n        x = 1\n    return tokens',
    );
    expect(got.error).toMatchObject({ type: 'TooLong', step: '1' });
  });

  it('says when nothing comes back, and when the name is gone', () => {
    const spec = find('m04-l03-write-rotate');
    expect(grade(spec, 'def rotate(pair, angle):\n    x, y = pair')).toMatchObject({
      ok: false,
      nothing: true,
    });
    const gone = grade(spec, 'def turn(pair, angle):\n    return pair');
    expect(gone.error).toMatchObject({ type: 'NameError', step: null });
  });

  it('blames the line that called a ready-made function, not the function', () => {
    const got = grade(
      find('m04-l02-write-mask'),
      'def causal_weights(scores):\n    return [softmax(1) for row in scores]',
    );
    expect(got.error).toMatchObject({ type: 'TypeError', step: '1', line: 2 });
  });

  it('accepts tuples for lists, and is not fooled by code that changes its input', () => {
    expect(
      grade(
        find('m04-l03-write-rotate'),
        'def rotate(p, a):\n    c, s = math.cos(a), math.sin(a)\n    return (p[0] * c - p[1] * s, p[1] * c + p[0] * s)',
      ).ok,
    ).toBe(true);
    const inPlace =
      'def generate(model, tokens, n, window):\n    for _ in range(n):\n        tokens.append(model(tokens[-window:]))\n    return tokens';
    expect(grade(find('m04-l05-write-generate'), inPlace).ok).toBe(true);
  });
});

describe('the numbers in the texts', () => {
  const printed = (id: string) => {
    const spec = find(id);
    return grade(spec, spec.solution).after!;
  };
  it('RoPE: pairs that are 3 apart get one score', () => {
    const scores = printed('m04-l03-write-rotate')
      .split('\n')
      .map((line) => line.split(':')[1].trim());
    expect(new Set(scores.slice(0, 3)).size).toBe(1);
    expect(new Set(scores).size).toBe(3);
  });
  it('attention: the blend is the one the lesson exported', () => {
    expect(printed('m04-l01-write-attention')).toContain('0.93');
  });
});
