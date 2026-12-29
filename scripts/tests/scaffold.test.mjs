// Tests for the scaffolder: it runs, it never overwrites, and what it creates is valid.
//
//   node --test "scripts/tests/*.test.mjs"

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import YAML from 'yaml';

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

test('scaffolds the web side as a draft: a plain piece, or a scene for a star lesson', () => {
  const out = mkdtempSync(path.join(tmpdir(), 'aio-scaffold-'));
  try {
    // Without web/ there is nothing to add to: the scaffolder says so instead of inventing it.
    let result = run(ID, '--web', '--out', out);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /web\/ does not exist/);

    mkdirSync(path.join(out, 'web', 'src'), { recursive: true });
    const cases = [
      { id: ID, piece: 'NeuronPiece.svelte', scene: false },
      {
        id: 'm10_reinforcement_learning/l01_q_learning',
        piece: 'QLearningPiece.svelte',
        scene: true,
      },
    ];
    for (const { id, piece, scene } of cases) {
      result = run(id, '--web', '--out', out);
      assert.equal(result.status, 0, result.stderr);
      const page = readFileSync(path.join(out, 'web/src/content/lessons', `${id}.mdx`), 'utf8');
      const component = readFileSync(path.join(out, 'web/src/lessons', id, piece), 'utf8');
      for (const text of [page, component]) assert.doesNotMatch(text, /\{\{\w+\}\}/);
      assert.match(page, /^status: draft$/m);
      // The frontmatter must parse whatever the title and summary contain (a colon, a quote).
      const frontmatter = YAML.parse(page.split('---')[1]);
      assert.equal(typeof frontmatter.summary, 'string');
      assert.equal(typeof frontmatter.title, 'string');
      assert.match(page, new RegExp(`^module: ${id.split('/')[0]}$`, 'm'));
      assert.ok(page.includes(`@lessons/${id}/${piece}`), 'the page does not import its piece');
      assert.match(page, /TODO\(scaffold\)/);
      // Prettier's MDX parser breaks JSX comments, which then break the build.
      assert.doesNotMatch(page, /\{\/\*/);
      const headings = [...page.matchAll(/^## (.+)$/gm)].map((m) => m[1]);
      assert.deepEqual(headings, [
        'The idea in one sentence',
        'Intuition',
        'Inside',
        'Code',
        'Pitfalls',
        'Check yourself',
        'Go deeper',
      ]);
      assert.equal(/<Scene\b/.test(component), scene, `${piece}: wrong kind of piece`);
      assert.ok(component.includes(`const LESSON = '${id}';`));
      // Every lesson owes a hands-on exercise and questions for the module test: start with both.
      assert.match(page, /<Predict\n {2}client:visible/);
      const questions = readFileSync(path.join(out, 'web/src/lessons', id, 'questions.ts'), 'utf8');
      assert.match(questions, /defineQuestions\(\[/);
      assert.match(questions, /TODO\(scaffold\)/);
    }
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('scaffolds a Java lesson as a Maven module and registers it in the parent pom', () => {
  const out = mkdtempSync(path.join(tmpdir(), 'aio-scaffold-'));
  try {
    const id = 'm14_java_ai/l02_embeddings_and_rag';
    const parent = path.join(out, 'lessons', 'm14_java_ai', 'pom.xml');
    mkdirSync(path.dirname(parent), { recursive: true });
    writeFileSync(
      parent,
      '<project>\n  <modules>\n    <module>common</module>\n  </modules>\n</project>\n',
    );
    const result = run(id, '--python', '--out', out);
    assert.equal(result.status, 0, result.stderr);
    const dir = path.join(out, 'lessons', id);
    const pkg = 'aiinsideout/m14_java_ai/l02_embeddings_and_rag';
    for (const file of [
      'pom.xml',
      'README.md',
      `src/main/java/${pkg}/EmbeddingsAndRag.java`,
      `src/main/java/${pkg}/Export.java`,
      `src/test/java/${pkg}/EmbeddingsAndRagTest.java`,
    ]) {
      assert.ok(existsSync(path.join(dir, file)), `${file} was not created`);
      assert.doesNotMatch(readFileSync(path.join(dir, file), 'utf8'), /\{\{\w+\}\}/);
    }
    assert.ok(!existsSync(path.join(dir, '__init__.py')), 'a Java lesson has no Python files');
    assert.match(
      readFileSync(parent, 'utf8'),
      /<module>common<\/module>\n    <module>l02_embeddings_and_rag<\/module>\n  <\/modules>/,
    );
    // Running it again adds nothing twice.
    run(id, '--python', '--out', out);
    assert.equal(readFileSync(parent, 'utf8').match(/l02_embeddings_and_rag/g).length, 1);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});
