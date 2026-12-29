// A long statement must fit in Python's limit, call by call.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { expect, it } from 'vitest';
import { chunks, chunkSize, examplesFrom } from './size';
import { BEFORE, statement } from './statement';

it('sorts and asks in a long statement without reaching the limit', async () => {
  const python = await loadPyodide();
  const harness = fileURLToPath(new URL('../python/harness.py', import.meta.url));
  python.runPython(fs.readFileSync(harness, 'utf8'));
  const call = (name: string, r: unknown) =>
    JSON.parse(python.globals.get(name)(JSON.stringify(r)));
  call('run', { pieces: [['0', BEFORE], ...statement.steps.map((s) => [s.id, s.solution])] });
  const name = (n: number) => [...String(n)].map((d) => 'abcdefghij'[Number(d)]).join('');
  const shop = (n: number, times: number) => ({
    text: `COMPRA CON TARJETA EN LA TIENDA ${name(n)} DE ${name(n + 7)} CENTRO`,
    times,
  });
  const known = Array.from({ length: 300 }, (_, n) => ({
    ...shop(n, 12),
    category: `kind ${n % 14}`,
  }));
  const examples = examplesFrom(known);
  expect(examples.length).toBeGreaterThanOrEqual(300);
  const texts = Array.from({ length: 400 }, (_, n) => shop(1000 + n, 1).text);
  const size = chunkSize(texts, 14);
  expect(size).toBeGreaterThan(20);
  for (const part of chunks(texts, size).slice(0, 2)) {
    const got = call('draw', {
      ask: { s: ['sort_all', [[examples, part]]], q: ['ask_next', [[examples, part]]] },
    });
    expect(got.s?.[0]).toHaveLength(size);
    expect(part).toContain(got.q?.[0]);
  }
}, 60_000);
