// Tests for the scaffolder: it runs, it never overwrites, and what it creates is valid.
//
//   node --test "scripts/tests/*.test.mjs"

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const run = (...args) =>
  spawnSync('node', [path.join(ROOT, 'scripts', 'new-lesson.mjs'), ...args], {
    encoding: 'utf8',
    cwd: ROOT,
  });
const ID = 'm02_neural_networks/l01_neuron';

test('--list prints every lesson of a block', () => {
  const result = run('--list', 'B01');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /m02_neural_networks\/l01_neuron\s+B01/);
  assert.doesNotMatch(result.stdout, /B02/);
});

test('rejects ids that are not in the curriculum, with a suggestion', () => {
  const result = run('m02_neural_networks/l09_nope');
  assert.equal(result.status, 2);
  assert.match(result.stderr, /did you mean m02_neural_networks\/l0/);
});

test('scaffolds the Python side, fills every placeholder and never overwrites', () => {
  const out = mkdtempSync(path.join(tmpdir(), 'aio-scaffold-'));
  try {
    let result = run(ID, '--python', '--out', out);
    assert.equal(result.status, 0, result.stderr);
    const dir = path.join(out, 'lessons', ID);
    for (const file of ['__init__.py', 'README.md', 'neuron.py', 'export.py', 'test_neuron.py']) {
      assert.ok(existsSync(path.join(dir, file)), `${file} was not created`);
      assert.doesNotMatch(
        readFileSync(path.join(dir, file), 'utf8'),
        /\{\{\w+\}\}/,
        `${file} has an unfilled placeholder`,
      );
    }
    assert.match(
      readFileSync(path.join(dir, 'export.py'), 'utf8'),
      /LESSON = "m02_neural_networks\/l01_neuron"/,
    );

    writeFileSync(path.join(dir, 'neuron.py'), '# mine\n');
    result = run(ID, '--python', '--out', out);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /exists\s+lessons\/m02_neural_networks\/l01_neuron\/neuron\.py/);
    assert.equal(readFileSync(path.join(dir, 'neuron.py'), 'utf8'), '# mine\n');
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});
