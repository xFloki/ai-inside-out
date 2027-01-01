// Tests for the lesson doctor. Each test builds a small, valid repository in a temporary folder,
// breaks one thing, and checks that the doctor reports exactly that rule (and says how to fix it).
//
//   node --test scripts/tests/

import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const DOCTOR = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'check-lessons.mjs');
const ID = 'm01_basics/l01_first';
const OTHER = 'm01_basics/l02_second';
const PY = `lessons/${ID}`;
const PAGE = `web/src/content/lessons/${ID}.mdx`;
const PIECE = `web/src/lessons/${ID}/FirstPiece.svelte`;

const prose = (words) => Array.from({ length: words }, (_, i) => `word${i % 50}`).join(' ');

const page = ({ status = 'ready', extra = '', words = 1000, frontmatter = {} } = {}) => {
  const fields = {
    title: 'First lesson',
    summary: 'What the learner understands.',
    module: 'm01_basics',
    order: 1,
    block: 'B01',
    level: 'intro',
    prerequisites: '[]',
    status,
    updated: '2026-12-28',
    ...frontmatter,
  };
  const yaml = Object.entries(fields)
    .filter(([, value]) => value !== undefined)
    .map(([key, value]) => `${key}: ${value}`)
    .join('\n');
  return `---
${yaml}
---
import FirstPiece from '@lessons/${ID}/FirstPiece.svelte';
import CodeFromRepo from '@kit/CodeFromRepo.astro';

Why does a line fit?

<FirstPiece client:visible />

## The idea in one sentence

${prose(words)}

## Intuition: small numbers

Text.

## Inside

Text with $x^2$ math.

## Code

<CodeFromRepo file="lessons/${ID}/first.py" region="core" />

## Pitfalls

Text.

## Check yourself

Text.

## Go deeper

Text.
${extra}
`;
};

const texts = { summary: 'What.', code: 'A function.', piece: 'A button.' };
const files = () => ({
  'curriculum.json': JSON.stringify({
    modules: [
      {
        id: 'm01_basics',
        title: 'Basics',
        summary: 'Why.',
        lessons: [
          { id: ID, title: 'First lesson', order: 1, block: 'B01', star: 1, ...texts },
          { id: OTHER, title: 'Second lesson', order: 2, block: 'B02', star: 0, ...texts },
        ],
      },
    ],
  }),
  'lessons/m01_basics/__init__.py': '"""Module."""\n',
  [`${PY}/__init__.py`]: '"""Lesson."""\n',
  [`${PY}/first.py`]:
    'import numpy as np\nfrom lessons.common.seeds import seed_everything\n\n# region: core\ndef f(x):\n    return x\n# endregion\n',
  [`${PY}/export.py`]: `from lessons.${ID.replace('/', '.')}.first import f\n`,
  [`${PY}/test_first.py`]: 'def test_f():\n    assert True\n',
  [`${PY}/README.md`]: `# First lesson\n\n[page](https://xfloki.github.io/ai-inside-out/basics/first/)\n\n![First](../../../web/public/media/${ID}/piece.gif)\n\n## Run it\n\n\`\`\`bash\nuv run python -m lessons.x\n\`\`\`\n`,
  [`web/public/data/${ID}/curve.json`]: JSON.stringify({
    meta: { format: 'aio-data/1', lesson: ID },
    data: [1, 2],
  }),
  [`web/public/media/${ID}/piece.gif`]: 'GIF89a',
  'web/src/styles/tokens.css':
    ':root { --c-token: #d1a741; --c-vector: #6de5f6; --surface: #111; --space-2: 8px; }\n',
  [PAGE]: page(),
  [PIECE]: `<script lang="ts">
  import { loadData } from '@core/data';
  import Piece from '@kit/Piece.svelte';
  import { helper } from './helper';
  let { title = 'x' } = $props();
  let count = $state(0);
</script>

<Piece {title}><button onclick={() => count++}>{count}</button></Piece>

<style>
  button { color: var(--c-token); background: color-mix(in oklab, var(--c-vector) 30%, transparent); padding: var(--space-2); }
</style>
`,
  [`web/src/lessons/${ID}/helper.ts`]: 'export const helper = 1;\n',
});

function makeRepo(overrides = {}) {
  const root = mkdtempSync(path.join(tmpdir(), 'aio-doctor-'));
  const all = { ...files(), ...overrides };
  for (const [relative, content] of Object.entries(all)) {
    if (content === null) continue;
    const target = path.join(root, relative);
    mkdirSync(path.dirname(target), { recursive: true });
    writeFileSync(target, content);
  }
  return root;
}

function doctor(root, ...args) {
  const result = spawnSync('node', [DOCTOR, '--root', root, ...args], { encoding: 'utf8' });
  return { status: result.status, output: result.stdout + result.stderr };
}

/** Builds a repo with the overrides and asserts the doctor fails with the given rule. */
function expectError(rule, overrides, { args = [], mentions = null } = {}) {
  const root = makeRepo(overrides);
  try {
    const { status, output } = doctor(root, ...args);
    assert.equal(status, 1, `expected the doctor to fail with [${rule}]\n${output}`);
    assert.match(output, new RegExp(`error\\s+\\[${rule}\\]`), output);
    assert.match(output, /fix:/, 'every finding says how to fix it');
    if (mentions) assert.match(output, mentions, output);
    const otherErrors = [...output.matchAll(/error\s+\[([a-z-]+)\]/g)]
      .map((m) => m[1])
      .filter((r) => r !== rule);
    assert.deepEqual(otherErrors, [], `only [${rule}] should fail\n${output}`);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

function expectClean(overrides, { args = [], warns = null } = {}) {
  const root = makeRepo(overrides);
  try {
    const { status, output } = doctor(root, ...args);
    assert.equal(status, 0, output);
    if (warns) assert.match(output, new RegExp(`warning\\s+\\[${warns}\\]`), output);
    else assert.doesNotMatch(output, /warning/, output);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

const piece = (body) => ({ [PIECE]: files()[PIECE].replace('</style>', `${body}\n</style>`) });
const script = (line) => ({
  [PIECE]: files()[PIECE].replace('let count = $state(0);', `let count = $state(0);\n  ${line}`),
});

test('a complete lesson passes with no findings', () => expectClean({}));

test('a draft lesson with scaffold placeholders only warns', () => {
  expectClean(
    { [PAGE]: page({ status: 'draft', words: 50, extra: 'TODO(scaffold)' }) },
    { warns: 'scaffold-todo' },
  );
});

// --- python
test('python-structure: missing tests', () =>
  expectError(
    'python-structure',
    { [`${PY}/test_first.py`]: null },
    { mentions: /no test_\*\.py/ },
  ));
test('python-structure: missing README', () =>
  expectError('python-structure', { [`${PY}/README.md`]: null }));
test('python-names: shadows the standard library', () => {
  expectError(
    'python-names',
    { [`${PY}/tokenize.py`]: 'x = 1\n' },
    { mentions: /standard-library module "tokenize"/ },
  );
});
test('python-imports: another lesson', () => {
  expectError('python-imports', {
    [`${PY}/first.py`]: `from lessons.m01_basics.l02_second.model import g\n# region: core\n# endregion\n`,
  });
});
test('python-imports: own lesson and common are fine', () => {
  expectClean({
    [`${PY}/extra.py`]: `import lessons.common.data\nfrom lessons.${ID.replace('/', '.')} import first\n`,
  });
});
test('readme: needs a Run it section', () =>
  expectError('readme', {
    [`${PY}/README.md`]: `# T\n/basics/first/\n![g](../../../web/public/media/${ID}/piece.gif)\n`,
  }));
test('readme: broken image', () => {
  expectError(
    'readme',
    {
      [`${PY}/README.md`]:
        files()[`${PY}/README.md`] + '\n![x](../../../web/public/media/nope.gif)\n',
    },
    { mentions: /does not exist/ },
  );
});
test('readme: broken image only warns while the lesson is a draft', () => {
  expectClean(
    {
      [PAGE]: page({ status: 'draft' }),
      [`${PY}/README.md`]:
        files()[`${PY}/README.md`] + '\n![x](../../../web/public/media/nope.gif)\n',
    },
    { warns: 'readme' },
  );
});
test('star-media: finished star lesson without a GIF', () =>
  expectError('star-media', {
    [`web/public/media/${ID}/piece.gif`]: null,
    [`${PY}/README.md`]: '# T\n/basics/first/\n## Run it\nuv run x\n',
  }));
test('scaffold-todo: an error once the lesson is ready', () =>
  expectError('scaffold-todo', {
    [`${PY}/first.py`]: files()[`${PY}/first.py`] + '# TODO(scaffold): x\n',
  }));

// --- data
test('export-data: data without export.py', () =>
  expectError('export-data', { [`${PY}/export.py`]: null }));
test('data-format: written for another lesson', () => {
  expectError('data-format', {
    [`web/public/data/${ID}/curve.json`]: JSON.stringify({
      meta: { format: 'aio-data/1', lesson: OTHER },
      data: 1,
    }),
  });
});
test('data-format: manifest and .bin out of sync', () => {
  expectError('data-format', {
    [`web/public/data/${ID}/w.tensors.json`]: JSON.stringify({
      meta: { format: 'aio-tensors/1', lesson: ID },
      file: 'w.bin',
      byteLength: 8,
      tensors: {},
    }),
    [`web/public/data/${ID}/w.bin`]: 'abcd',
  });
});
test('data-format: third-party JSON only warns', () =>
  expectClean(
    { [`web/public/data/${ID}/tokenizer.json`]: '{"version": "1.0"}' },
    { warns: 'data-format' },
  ));
test('data-budget: file over 5 MB', () =>
  expectError('data-budget', {
    [`web/public/data/${ID}/big.bin`]: Buffer.alloc(5 * 1024 * 1024 + 1),
  }));
test('media-budget: GIF over 4 MB', () =>
  expectError('media-budget', {
    [`web/public/media/${ID}/piece.gif`]: Buffer.alloc(4 * 1024 * 1024 + 1),
  }));

// --- page
test('frontmatter: unknown and missing fields', () => {
  expectError(
    'frontmatter',
    { [PAGE]: page({ frontmatter: { draft: 'false', level: undefined } }) },
    { mentions: /Unknown frontmatter field "draft"/ },
  );
});
test('frontmatter: block must match the curriculum', () =>
  expectError(
    'frontmatter',
    { [PAGE]: page({ frontmatter: { block: 'B09' } }) },
    { mentions: /curriculum\.json says B01/ },
  ));
test('frontmatter: unknown prerequisite', () =>
  expectError('frontmatter', {
    [PAGE]: page({ frontmatter: { prerequisites: '[m09_x/l01_y]' } }),
  }));
test('frontmatter: summary too long', () =>
  expectError('frontmatter', { [PAGE]: page({ frontmatter: { summary: 'x'.repeat(221) } }) }));
test('sections: missing', () =>
  expectError(
    'sections',
    { [PAGE]: page().replace('## Pitfalls', '## Traps') },
    { mentions: /"## Pitfalls"/ },
  ));
test('sections: out of order', () => {
  expectError('sections', {
    [PAGE]: page()
      .replace('## Pitfalls', '## X')
      .replace('## Go deeper', '## Pitfalls')
      .replace('## X', '## Go deeper'),
  });
});
test('has-piece: no island', () =>
  expectError('has-piece', { [PAGE]: page().replace('<FirstPiece client:visible />', '') }));
test('has-piece: piece after the first heading', () => {
  expectError('has-piece', {
    [PAGE]: page()
      .replace('<FirstPiece client:visible />\n', '')
      .replace('## Inside\n', '## Inside\n\n<FirstPiece client:visible />\n'),
  });
});
test('code-from-repo: missing file', () =>
  expectError('code-from-repo', { [PAGE]: page().replace('first.py', 'nope.py') }));
test('code-from-repo: missing region', () =>
  expectError(
    'code-from-repo',
    { [PAGE]: page().replace('region="core"', 'region="forward"') },
    { mentions: /Regions in that file: core/ },
  ));
test('word-count: too short for a finished lesson', () =>
  expectError('word-count', { [PAGE]: page({ words: 300 }) }));
test('word-count: too long', () => expectError('word-count', { [PAGE]: page({ words: 2100 }) }));
test('word-count: code, math and tags do not count', () => {
  expectClean({
    [PAGE]: page({
      words: 880,
      extra: '```python\n' + prose(2000) + '\n```\n\n$$\n' + prose(500) + '\n$$\n',
    }),
  });
});
const optional = (words) => `<Optional title="More">\n${prose(words)}\n</Optional>\n`;
test('word-count: an <Optional> section does not count', () =>
  expectClean({ [PAGE]: page({ words: 1750, extra: optional(280) }) }));
test('optional: a section that is too long', () =>
  expectError('optional', { [PAGE]: page({ extra: optional(320) }) }));
test('optional: too many sections', () =>
  expectError('optional', { [PAGE]: page({ extra: optional(20).repeat(3) }) }));
test('lesson-links: unknown lesson id in the text', () =>
  expectError('lesson-links', { [PAGE]: page({ extra: 'See m07_rag/l09_nope for more.' }) }));
test('base-path: hard-coded link in the page', () =>
  expectError('base-path', { [PAGE]: page({ extra: 'See [the glossary](/glossary/).' }) }));
test('page-python: finished page without Python', () => {
  const root = makeRepo({ [PAGE]: page().replace(/<CodeFromRepo[^>]*>/, '') });
  rmSync(path.join(root, PY), { recursive: true });
  rmSync(path.join(root, 'web/public/data'), { recursive: true });
  const { status, output } = doctor(root);
  rmSync(root, { recursive: true, force: true });
  assert.equal(status, 1);
  assert.match(output, /error\s+\[page-python\]/);
});
test('unknown-lesson: folder that is not in the curriculum', () =>
  expectError('unknown-lesson', { 'lessons/m01_basics/l07_extra/__init__.py': '' }));
test('unknown-lesson: only caches left where a renamed lesson was', () =>
  expectClean({ 'lessons/m01_basics/l07_old/__pycache__/x.cpython-313.pyc': 'x' }));
test('unknown-lesson: stray module folder', () =>
  expectError('unknown-lesson', { 'lessons/utils/x.py': '' }));

// --- components
test('raw-color: hex', () =>
  expectError('raw-color', piece('  .a { fill: #ff0000; }'), { mentions: /#ff0000/ }));
test('raw-color: rgb()', () =>
  expectError('raw-color', piece('  .a { stroke: rgb(255 0 0 / 0.5); }')));
test('raw-color: named color', () =>
  expectError('raw-color', piece('  .a { background: white; }')));
test('raw-color: named color in an attribute', () =>
  expectError('raw-color', script('const attrs = { fill: "red" };')));
test('raw-color: an explained exception is allowed', () => {
  expectClean(
    script('const stops = ["#000000"]; // doctor-allow raw-color: canvas gradient needs numbers'),
  );
});
test('raw-color: anchors and Svelte blocks are not colors', () => {
  expectClean({
    [PIECE]: files()[PIECE].replace(
      '<Piece {title}>',
      '<Piece {title}>{#each [1] as a}<a href="#add">{a}</a>{/each}',
    ),
  });
});
test('unknown-token: typo in a token name', () =>
  expectError('unknown-token', piece('  .a { color: var(--c-vektor); }'), {
    mentions: /--c-vector/,
  }));
test('unknown-token: locally defined properties are fine', () =>
  expectClean(piece('  .a { --w: 3px; width: var(--w); }')));
test('base-path: fetch with an absolute path', () =>
  expectError('base-path', script(`fetch('/data/${ID}/curve.json');`)));
test('base-path: BASE_URL used directly', () =>
  expectError('base-path', script('const b = import.meta.env.BASE_URL;')));
test('cross-imports: another lesson', () =>
  expectError('cross-imports', script(`import X from '@lessons/${OTHER}/X.svelte';`)));
test('cross-imports: relative path out of the lesson', () =>
  expectError('cross-imports', script("import { y } from '../../../pages/y';")));
test('cross-imports: module _shared is fine', () =>
  expectClean(script("import { z } from '@lessons/m01_basics/_shared/z';")));
test('cross-imports: the base of the games is fine, a game is not', () => {
  expectClean(script("import { World } from '@/games/world';"));
  expectError('cross-imports', script("import { Run } from '@/build/ghost/game';"));
});
test('svelte-runes: export let', () =>
  expectError('svelte-runes', script('export let value = 1;')));
test('svelte-runes: on:click', () =>
  expectError('svelte-runes', { [PIECE]: files()[PIECE].replace('onclick=', 'on:click=') }));
test('remote-url: CDN fetch', () =>
  expectError('remote-url', script("fetch('https://cdn.example.com/model.bin');")));
test('wall-clock: timers warn', () =>
  expectClean(script('setInterval(() => count++, 100);'), { warns: 'wall-clock' }));

// --- prose
test('spelling: British spelling in a finished page', () => {
  expectError(
    'spelling',
    {
      [PAGE]: page({
        extra: 'Tokenisation changes the colour. A supervised, precise exercise is fine.',
      }),
    },
    { mentions: /Tokenisation → Tokenization.*colour → color/ },
  );
});
test('spelling: code and links are ignored', () => {
  expectClean({ [PAGE]: page({ extra: 'Use `colour` here.\n\n```python\nnormalise = 1\n```\n' }) });
});
test('voice: hype, exclamation marks and emoji warn', () => {
  const root = makeRepo({ [PAGE]: page({ extra: 'This revolutionary idea works! 🚀' }) });
  const { status, output } = doctor(root);
  rmSync(root, { recursive: true, force: true });
  assert.equal(status, 0, output);
  assert.equal([...output.matchAll(/warning\s+\[voice\]/g)].length, 3, output);
});
test('--files maps paths to lessons and ignores the rest', () => {
  const root = makeRepo({ [PAGE]: page().replace('## Pitfalls', '## Traps') });
  const inside = doctor(
    root,
    '--files',
    path.join(root, PIECE),
    path.join(root, 'curriculum.json'),
  );
  const outside = doctor(root, '--files', path.join(root, 'curriculum.json'));
  rmSync(root, { recursive: true, force: true });
  assert.equal(inside.status, 1, inside.output);
  assert.match(inside.output, /in 1 lesson\./);
  assert.equal(outside.status, 0);
});

// --- repository
const courseMap = (change) => {
  const map = JSON.parse(files()['curriculum.json']);
  change(map.modules[0].lessons, map);
  return { 'curriculum.json': JSON.stringify(map, null, 2) };
};
test('curriculum: the same id twice', () =>
  expectError(
    'curriculum',
    courseMap((_, map) => map.modules.push({ ...map.modules[0], lessons: [] })),
    { mentions: /m01_basics: this id appears twice/ },
  ));
test('curriculum: a lesson in the wrong module', () =>
  expectError(
    'curriculum',
    courseMap((lessons) => (lessons[1].id = 'm02_other/l02_second')),
    { mentions: /not a lesson id of m01_basics/ },
  ));
test('curriculum: an unknown star value', () =>
  expectError(
    'curriculum',
    courseMap((lessons) => (lessons[1].star = true)),
    { mentions: /curriculum\.json:\d+\n.*"star" is true/ },
  ));
test('curriculum: a lesson without its texts', () =>
  expectError(
    'curriculum',
    courseMap((lessons) => {
      delete lessons[0].piece;
      lessons[0].code = '';
    }),
    { mentions: /no text in "code", "piece"/ },
  ));
test('curriculum: lessons out of order', () =>
  expectError(
    'curriculum',
    courseMap((lessons) => lessons.reverse()),
    { mentions: /"order" is 2, but it is lesson 1/ },
  ));
test('curriculum: lesson data copied into curriculum.ts', () => {
  const site = (code) => ({ 'web/src/data/curriculum.ts': `/** "${ID}". */\n${code}\n` });
  expectClean(site("import map from '../../../curriculum.json';"));
  expectError('curriculum', site(`const OPTIONAL = new Set(['${OTHER}']);`), {
    mentions: /curriculum\.ts:2\n.*a second copy again/,
  });
});

// --- ownership
function gitRepo(overrides = {}) {
  const root = makeRepo(overrides);
  const git = (...args) =>
    execFileSync('git', args, { cwd: root, encoding: 'utf8', stdio: 'pipe' });
  git('init', '-q', '-b', 'trunk');
  git('config', 'user.email', 'test@example.com');
  git('config', 'user.name', 'Test');
  git('config', 'commit.gpgsign', 'false');
  git('add', '-A');
  git('commit', '-q', '-m', 'base');
  git('checkout', '-q', '-b', 'work');
  return { root, git };
}

test('ownership: a thread with two blocks may change the paths of both', () => {
  const file = `lessons/${OTHER}/second.py`;
  const root = makeRepo({ [file]: 'X = 1\n' });
  try {
    const owns = (blocks) =>
      !/\[ownership\]/.test(
        doctor(root, '--block', blocks, '--changed', `${PY}/first.py`, file).output,
      );
    assert.equal(owns('B01'), false);
    assert.equal(owns('B02'), false);
    assert.equal(owns('B01,B02'), true);
    assert.match(doctor(root, '--block', 'B01,B99', '--changed', file).output, /B99: no lesson/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('ownership: changes inside the block pass, outside fail, declared fixes warn', () => {
  const { root, git } = gitRepo();
  try {
    writeFileSync(
      path.join(root, PY, 'first.py'),
      readFileSync(path.join(root, PY, 'first.py'), 'utf8') + '# more\n',
    );
    mkdirSync(path.join(root, 'docs/status'), { recursive: true });
    writeFileSync(path.join(root, 'docs/status/B01.md'), '# B01\n');
    git('add', '-A');
    git('commit', '-q', '-m', 'feat(B01): work');
    let result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 0, result.output);

    // An unstaged change to an owned, tracked file (porcelain line " M path") is fine.
    writeFileSync(path.join(root, 'docs/status/B01.md'), '# B01\n\nmore\n');
    result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 0, result.output);

    writeFileSync(
      path.join(root, 'curriculum.json'),
      readFileSync(path.join(root, 'curriculum.json'), 'utf8') + '\n',
    );
    git('add', '-A');
    git('commit', '-q', '-m', 'feat(B01): sneaky');
    result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 1, result.output);
    assert.match(result.output, /error\s+\[ownership\] curriculum\.json/);

    // The other block's lesson is not ours either.
    result = doctor(root, '--block', 'B02', '--base', 'trunk');
    assert.match(result.output, new RegExp(`error\\s+\\[ownership\\] ${PY}/first.py`));

    // Restoring the file clears the finding.
    git('revert', '--no-edit', 'HEAD');
    result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 0, result.output);

    // A declared shared fix is allowed, with a reminder.
    mkdirSync(path.join(root, 'web/src/kit'), { recursive: true });
    writeFileSync(path.join(root, 'web/src/kit/Piece.svelte'), '<div></div>\n');
    git('add', '-A');
    git('commit', '-q', '-m', 'fix(kit): piece overflow');
    result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 0, result.output);
    assert.match(result.output, /warning\s+\[ownership\] web\/src\/kit\/Piece\.svelte/);

    // Uncommitted changes count too.
    writeFileSync(path.join(root, 'uv.lock'), 'x\n');
    result = doctor(root, '--block', 'B01', '--base', 'trunk');
    assert.equal(result.status, 1);
    assert.match(result.output, /Lockfiles are committed by the integrator/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('ownership: compares with origin/main unless --base says otherwise', () => {
  const { root, git } = gitRepo();
  try {
    writeFileSync(path.join(root, 'curriculum.json'), files()['curriculum.json'] + '\n');
    git('commit', '-q', '-a', '-m', 'feat(B01): sneaky');
    let result = doctor(root, '--block', 'B01');
    assert.equal(result.status, 0, result.output);
    assert.match(result.output, /warning\s+\[ownership\]/);
    assert.match(result.output, /git fetch origin main/);

    git('update-ref', 'refs/remotes/origin/main', 'trunk');
    result = doctor(root, '--block', 'B01');
    assert.equal(result.status, 1, result.output);
    assert.match(result.output, /error\s+\[ownership\] curriculum\.json/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

// ------------------------------------------------------------------ Java lessons
const JAVA_ID = 'm02_java/l01_hello';
const JAVA_DIR = `lessons/${JAVA_ID}`;
const JAVA_SRC = `${JAVA_DIR}/src/main/java/aiinsideout/m02_java/l01_hello`;
const JAVA_TEST = `${JAVA_DIR}/src/test/java/aiinsideout/m02_java/l01_hello/HelloTest.java`;
const javaLesson = (overrides = {}) => {
  const curriculum = JSON.parse(files()['curriculum.json']);
  curriculum.modules.push({
    id: 'm02_java',
    title: 'Java',
    summary: 'Why.',
    lessons: [
      {
        id: JAVA_ID,
        title: 'Hello',
        order: 1,
        block: 'B03',
        star: 0,
        language: 'java',
        ...texts,
      },
    ],
  });
  return {
    'curriculum.json': JSON.stringify(curriculum),
    'lessons/m02_java/pom.xml':
      '<project><modules><module>l01_hello</module></modules></project>\n',
    [`${JAVA_DIR}/pom.xml`]: '<project></project>\n',
    [`${JAVA_DIR}/README.md`]:
      '# Hello\n\n[page](https://xfloki.github.io/ai-inside-out/java/hello/)\n\n## Run it\n\n```bash\nmvn -q -f lessons/m02_java/pom.xml -pl l01_hello -am test\n```\n',
    [`${JAVA_SRC}/Hello.java`]:
      'class Hello {\n  // region: core\n  int f() { return 1; }\n  // endregion\n}\n',
    [`${JAVA_SRC}/Export.java`]: 'class Export {}\n',
    [JAVA_TEST]: 'class HelloTest {}\n',
    [`web/public/data/${JAVA_ID}/example.json`]: JSON.stringify({
      meta: { format: 'aio-data/1', lesson: JAVA_ID },
      data: [1],
    }),
    ...overrides,
  };
};

test('java-structure: a Maven lesson with code, tests and an Export class passes', () => {
  expectClean(javaLesson());
});

test('java-structure: code without a *Test.java', () => {
  expectError('java-structure', javaLesson({ [JAVA_TEST]: null }), { mentions: /JUnit/ });
});

test('java-structure: the parent pom does not list the lesson', () => {
  expectError(
    'java-structure',
    javaLesson({ 'lessons/m02_java/pom.xml': '<project><modules></modules></project>\n' }),
    { mentions: /<module>l01_hello<\/module>/ },
  );
});

test('java-structure: Python files do not belong in a Java lesson', () => {
  expectError('java-structure', javaLesson({ [`${JAVA_DIR}/export.py`]: 'x = 1\n' }));
});

test('export-data: a Java lesson needs an Export class for its data', () => {
  expectError('export-data', javaLesson({ [`${JAVA_SRC}/Export.java`]: null }), {
    mentions: /Export class/,
  });
});

test('readme: a Java lesson documents mvn commands', () => {
  expectError(
    'readme',
    javaLesson({
      [`${JAVA_DIR}/README.md`]:
        '# Hello\n\n[page](https://xfloki.github.io/ai-inside-out/java/hello/)\n\n## Run it\n\nuv run x\n',
    }),
    { mentions: /mvn/ },
  );
});

test('python-structure: a folder with only __pycache__ is a leftover, not a lesson', () => {
  expectClean({ [`lessons/${OTHER}/__pycache__/second.cpython-313.pyc`]: 'x' });
});

test('lesson-links: a direct link to another lesson warns, LessonLink does not', () => {
  const direct = `See <a href={lessonHref('${OTHER}')}>the next one</a>.`;
  expectClean({ [PAGE]: page({ extra: direct }) }, { warns: 'lesson-links' });
  expectClean({ [PAGE]: page({ extra: 'See [it](../second/).' }) }, { warns: 'lesson-links' });
  expectClean({ [PAGE]: page({ extra: `See <LessonLink id="${OTHER}" />.` }) });
});

test('hands-on: a finished page needs an exercise and module-test questions', () => {
  const kit = { 'web/src/kit/exercises/Predict.svelte': '<div></div>\n' };
  const questions = { [`web/src/lessons/${ID}/questions.ts`]: 'export default [];\n' };
  expectClean({ ...kit, ...questions }, { warns: 'hands-on' });
  expectClean(
    { ...kit, [PAGE]: page({ extra: '<Predict client:visible />' }) },
    { warns: 'hands-on' },
  );
  expectClean({ ...kit, ...questions, [PAGE]: page({ extra: '<Predict client:visible />' }) });
});
test('hands-on: an optional lesson needs no module-test questions', () => {
  const map = JSON.parse(files()['curriculum.json']);
  map.modules[0].lessons[0].optional = true;
  expectClean({
    'web/src/kit/exercises/Predict.svelte': '<div></div>\n',
    'curriculum.json': JSON.stringify(map),
    [PAGE]: page({ extra: '<Predict client:visible />' }),
  });
});
