// Rules for a lesson's code folder, lessons/<lessonId>/.

import path from 'node:path';
import { checkJava, exporterOf, isJava } from './java.mjs';
import { isFinished } from './page-file.mjs';
import { checkScaffoldTodos } from './prose.mjs';
import { checkReadme } from './readme.mjs';
import { exists, isDir, read, walk } from './repo.mjs';
import { error, scan, warn } from './report.mjs';

// File names that would shadow the standard library when a script is run by path.
const STDLIB_SHADOWS = new Set(
  `abc argparse array ast asyncio base64 bisect builtins calendar cmath code codecs collections
   copy csv ctypes dataclasses datetime decimal difflib dis email enum fractions functools glob
   gzip hashlib heapq html http inspect io itertools json keyword linecache logging math numbers
   operator os pathlib pickle platform pprint profile queue random re secrets select shutil signal
   socket sqlite3 statistics string struct symbol sys tempfile test textwrap threading time
   timeit token tokenize trace types typing unittest uuid warnings weakref zipfile zlib`.split(
    /\s+/,
  ),
);

export function checkPython(id, lesson) {
  const dir = `lessons/${id}`;
  if (!isDir(dir)) return;
  const files = walk(dir);
  // Git leaves __pycache__ behind when a branch switch removes a lesson: that is not a lesson.
  if (files.length === 0) return;
  const names = files.map((f) => f.slice(dir.length + 1));
  const java = isJava(id);
  if (java) checkJava(id);

  if (!java && !names.includes('__init__.py'))
    error(
      'python-structure',
      id,
      dir,
      null,
      'Missing __init__.py.',
      `Create ${dir}/__init__.py with a one-line docstring (or run \`pnpm new:lesson ${id} --python\`, which adds missing files only).`,
    );
  if (!java && !exists(`lessons/${id.split('/')[0]}/__init__.py`))
    error(
      'python-structure',
      id,
      `lessons/${id.split('/')[0]}`,
      null,
      'The module folder has no __init__.py.',
      'Create it with a one-line docstring.',
    );
  if (!names.includes('README.md'))
    error(
      'python-structure',
      id,
      dir,
      null,
      'Missing README.md.',
      `Run \`pnpm new:lesson ${id} --python\` to create it from the template, then fill it in.`,
    );
  // A Java lesson has no Python: checkJava already reported any .py file it found.
  const pythonFiles = java ? [] : names.filter((n) => n.endsWith('.py'));
  const hasCode = pythonFiles.some(
    (n) => n !== '__init__.py' && !path.basename(n).startsWith('test_'),
  );
  if (hasCode && !pythonFiles.some((n) => path.basename(n).startsWith('test_'))) {
    error(
      'python-structure',
      id,
      dir,
      null,
      'The lesson has code but no test_*.py.',
      'Add a test that checks something a learner could verify: a shape, a hand-computed value, a loss that goes down. See lessons/AGENTS.md.',
    );
  }

  for (const name of java ? [] : names) {
    for (const part of name.split('/')) {
      const stem = part.replace(/\.py$/, '');
      if ((part.endsWith('.py') || !part.includes('.')) && STDLIB_SHADOWS.has(stem)) {
        error(
          'python-names',
          id,
          `${dir}/${name}`,
          null,
          `"${part}" has the same name as the standard-library module "${stem}".`,
          `Rename it (for example ${stem}_scratch.py or my_${stem}.py). When a script in this folder is run by path, Python would import this file instead of the real "${stem}".`,
        );
      }
    }
  }

  const own = `lessons.${id.replace('/', '.')}`;
  for (const name of pythonFiles) {
    const file = `${dir}/${name}`;
    const text = read(file);
    scan(
      text,
      /^[ \t]*(?:from|import)[ \t]+(lessons(?:\.[A-Za-z0-9_]+)*)/gm,
      'python-imports',
      (match, line) => {
        const target = match[1];
        if (
          target === 'lessons' ||
          target === own ||
          target.startsWith(`${own}.`) ||
          target === 'lessons.common' ||
          target.startsWith('lessons.common.')
        )
          return;
        error(
          'python-imports',
          id,
          file,
          line,
          `Imports ${target}, which is another lesson.`,
          `A lesson imports only itself (${own}), lessons.common and third-party packages. Copy the small piece you need into this lesson, or export your own small version, and link to the other lesson in the README.`,
        );
      },
    );
    checkScaffoldTodos(id, file, text);
  }

  if (names.includes('README.md')) checkReadme(id, lesson);

  // export.py <-> data
  const dataFiles = walk(`web/public/data/${id}`);
  const exporter = exporterOf(id);
  if (exporter && dataFiles.length === 0) {
    (isFinished(id) ? error : warn)(
      'export-data',
      id,
      exporter,
      null,
      `${path.basename(exporter)} exists but web/public/data/${id}/ is empty.`,
      java
        ? "Run the Export class (the command is in the lesson's README) and commit the files it writes."
        : `Run \`uv run python -m ${own}.export\` and commit the files it writes.`,
    );
  }
}
