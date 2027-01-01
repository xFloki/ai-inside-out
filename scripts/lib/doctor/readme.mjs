// Rules for a lesson's README, the GitHub face of the lesson.

import path from 'node:path';
import { isJava } from './java.mjs';
import { isFinished } from './page-file.mjs';
import { checkProse, checkScaffoldTodos, plainProse } from './prose.mjs';
import { exists, read, walk } from './repo.mjs';
import { error, lineAt, warn } from './report.mjs';

export function checkReadme(id, lesson) {
  const java = isJava(id);
  const dir = `lessons/${id}`;
  const file = `${dir}/README.md`;
  const text = read(file);
  if (!/^# \S/m.test(text))
    error(
      'readme',
      id,
      file,
      1,
      'The README has no "# Title" heading.',
      `Start it with "# ${lesson?.title ?? 'Lesson title'}".`,
    );
  const runner = java ? 'mvn' : 'uv run';
  if (!/^## Run it\b/im.test(text) || !text.includes(`${runner} `))
    error(
      'readme',
      id,
      file,
      null,
      `The README has no "## Run it" section with \`${runner}\` commands.`,
      `Add a "## Run it" section with the exact commands (demo, export, tests) and the expected output. See scripts/templates/${java ? 'java' : 'python'}/README.md.tmpl.`,
    );
  const urlPath = `/${id
    .split('/')
    .map((p) => p.replace(/^[a-z]\d+_/, '').replaceAll('_', '-'))
    .join('/')}/`;
  if (!text.includes(urlPath))
    warn(
      'readme',
      id,
      file,
      null,
      'The README does not link to the interactive page.',
      `Link to https://xfloki.github.io/ai-inside-out${urlPath} near the top.`,
    );
  checkScaffoldTodos(id, file, text);
  checkProse(id, file, plainProse(text));
  // Images in the README must exist (GitHub would show a broken image).
  for (const match of text
    .replace(/<!--[\s\S]*?-->/g, (s) => s.replace(/[^\n]/g, ' '))
    .matchAll(/!\[[^\]]*\]\(([^)\s]+)[^)]*\)/g)) {
    const target = match[1];
    if (/^https?:/.test(target)) continue;
    const resolved = path.posix.normalize(`${dir}/${target}`);
    if (!exists(resolved))
      (isFinished(id) ? error : warn)(
        'readme',
        id,
        file,
        lineAt(text, match.index),
        `The image ${target} does not exist.`,
        `Images in a lesson README are captured media under web/public/media/${id}/. Run \`pnpm capture ${id}\` or fix the path (from this README it starts with ../../../web/public/media/).`,
      );
  }
  if (lesson?.star && isFinished(id)) {
    const gifs = walk(`web/public/media/${id}`).filter((f) => f.endsWith('.gif'));
    if (gifs.length === 0)
      error(
        'star-media',
        id,
        `web/public/media/${id}`,
        null,
        'This is a star lesson marked as finished, but it has no captured GIF.',
        `Run \`pnpm capture ${id}\` and commit web/public/media/${id}/.`,
      );
    else if (!/!\[[^\]]*\]\([^)]*web\/public\/media\/[^)]*\.gif[^)]*\)/.test(text))
      error(
        'star-media',
        id,
        file,
        null,
        'The README of a finished star lesson does not embed its GIF.',
        `Add ![${lesson.title}](../../../${gifs[0]}) under the summary.`,
      );
  }
}
