// Rules for a lesson page: its anatomy, its pieces, the code it shows, its length and its links.

import path from 'node:path';
import { checkFrontmatter } from './frontmatter.mjs';
import { isFinished, page, statusOf } from './page-file.mjs';
import { checkProse, checkScaffoldTodos, countWords, proseOf } from './prose.mjs';
import { exists, isDir, lessonsById, read, walk } from './repo.mjs';
import { error, lineAt, scan, warn } from './report.mjs';
import { OPTIONAL_MAX, OPTIONAL_WORDS_MAX, WORDS_MAX, WORDS_MIN } from './rules.mjs';
import { checkWebImports } from './web-imports.mjs';

const LESSON_ID_ANYWHERE = /\bm\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+\b/g;

// The anatomy of a lesson page: these h2 headings, in this order (docs/CONVENTIONS.md, section 7).
// The hook has no heading: it is whatever comes before the first h2.
const SECTIONS = [
  { name: 'The idea in one sentence', pattern: /^the idea in one sentence$/i },
  { name: 'Intuition', pattern: /^intuition\b/i },
  { name: 'Inside', pattern: /^inside\b/i },
  { name: 'Code', pattern: /^code\b/i },
  { name: 'Pitfalls', pattern: /^pitfalls\b/i },
  { name: 'Check yourself', pattern: /^check yourself$/i },
  { name: 'Go deeper', pattern: /^go deeper$/i },
];

// Lessons whose curriculum entry says "Code: none".
const NO_PYTHON = new Set(['m00_start_here/l01_map_of_ai']);

export function checkPage(id, lesson) {
  const p = page(id);
  if (!p) return;
  const view = { ...p, id, lesson, finished: isFinished(id), prose: proseOf(p.body) };
  checkFrontmatter(view);
  const firstHeadingLine = checkSections(view);
  checkPieces(view, firstHeadingLine);
  checkCodeFromRepo(view);
  checkProse(id, p.file, view.prose, p.bodyLine);
  checkLength(view);
  checkPractice(view);
  checkLinks(view);
  checkWebImports(id, p.file, p.body, p.bodyLine);
  checkScaffoldTodos(id, p.file, p.text);
  checkPythonSide(view);
}

/** The anatomy headings, in order. Returns the line of the first h2. */
function checkSections({ id, file, prose, bodyLine, finished }) {
  const proseLines = prose.split('\n');
  const headings = [];
  proseLines.forEach((line, i) => {
    const match = /^##\s+(.+?)\s*#*\s*$/.exec(line);
    if (match) headings.push({ text: match[1].replace(/[*_`]/g, '').trim(), line: bodyLine + i });
  });
  let cursor = 0;
  const missing = [];
  for (const section of SECTIONS) {
    const index = headings.findIndex((h, i) => i >= cursor && section.pattern.test(h.text));
    if (index === -1) {
      const elsewhere = headings.find((h) => section.pattern.test(h.text));
      if (elsewhere)
        error(
          'sections',
          id,
          file,
          elsewhere.line,
          `The section "${section.name}" is out of order.`,
          `The order is: ${SECTIONS.map((s) => s.name).join(' → ')}.`,
        );
      else missing.push(section.name);
    } else {
      cursor = index + 1;
    }
  }
  if (missing.length) {
    (finished ? error : warn)(
      'sections',
      id,
      file,
      null,
      `Missing section${missing.length === 1 ? '' : 's'}: ${missing.map((m) => `"## ${m}"`).join(', ')}.`,
      `Every lesson has these h2 sections, in order: ${SECTIONS.map((s) => s.name).join(' → ')}. A heading may add a subtitle after the name ("## Intuition: three points and a line"). Copy the structure of the reference lesson.`,
    );
  }
  return headings[0]?.line ?? Infinity;
}

/** At least one piece, and the hook has one. */
function checkPieces({ id, file, body, bodyLine, finished }, firstHeadingLine) {
  const islands = [
    ...body.matchAll(/<([A-Z][A-Za-z0-9.]*)\b[^<>]*?\bclient:(load|visible|idle|only|media)\b/g),
  ].map((m) => ({ name: m[1], line: bodyLine + lineAt(body, m.index) - 1 }));
  if (islands.length === 0) {
    (finished ? error : warn)(
      'has-piece',
      id,
      file,
      null,
      'The page has no interactive piece (no component with a client: directive).',
      'Put the star piece in the hook, before the first h2: <YourPiece client:visible />. Play first, theory after.',
    );
  } else if (islands[0].line > firstHeadingLine) {
    (finished ? error : warn)(
      'has-piece',
      id,
      file,
      islands[0].line,
      'The first interactive piece comes after the first heading.',
      'The hook is one question and a piece that can be played immediately, before "## The idea in one sentence".',
    );
  }
}

/** Every CodeFromRepo points at an existing file and region. */
function checkCodeFromRepo({ id, file, body, bodyLine }) {
  for (const match of body.matchAll(/<CodeFromRepo\b([^>]*)\/?>/g)) {
    const line = bodyLine + lineAt(body, match.index) - 1;
    const attribute = (name) =>
      new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|\\{\\s*["'\`]([^"'\`]*)["'\`]\\s*\\})`)
        .exec(match[1])
        ?.slice(1)
        .find((v) => v !== undefined);
    const target = attribute('file') ?? attribute('path') ?? attribute('src');
    const region = attribute('region');
    if (!target) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        'CodeFromRepo has no file attribute.',
        `Use <CodeFromRepo file="lessons/${id}/model.py" region="name" />.`,
      );
      continue;
    }
    const candidates = [target, `lessons/${target}`, `lessons/${id}/${target}`].map((c) =>
      path.posix.normalize(c),
    );
    const resolved = candidates.find((c) => exists(c) && !isDir(c));
    if (!resolved) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        `CodeFromRepo points at "${target}", which does not exist.`,
        `Give the path from the repo root, for example lessons/${id}/model.py.`,
      );
      continue;
    }
    if (!resolved.startsWith(`lessons/${id}/`) && !resolved.startsWith('lessons/common/')) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        `CodeFromRepo shows ${resolved}, which belongs to another lesson.`,
        `Show code from lessons/${id}/ or lessons/common/ only. Link to the other lesson instead.`,
      );
    }
    if (region) {
      const source = read(resolved);
      const escaped = region.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const start = new RegExp(`^[ \\t]*(#|//)\\s*region:\\s*${escaped}\\s*$`, 'm').exec(source);
      if (!start) {
        const known = [...source.matchAll(/^[ \t]*(?:#|\/\/)\s*region:\s*(\S+)\s*$/gm)].map(
          (m) => m[1],
        );
        error(
          'code-from-repo',
          id,
          file,
          line,
          `${resolved} has no region "${region}".`,
          known.length
            ? `Regions in that file: ${known.join(', ')}. Mark one with "# region: ${region}" and "# endregion".`
            : `Mark the code with "# region: ${region}" on the line before it and "# endregion" on the line after it.`,
        );
      } else if (
        !/^[ \t]*(#|\/\/)\s*endregion\b/m.test(source.slice(start.index + start[0].length))
      ) {
        error(
          'code-from-repo',
          id,
          file,
          line,
          `Region "${region}" in ${resolved} is never closed.`,
          'Add "# endregion" after the last line of the region.',
        );
      }
    }
  }
}

/** Words on the page, and in its <Optional> sections. */
function checkLength({ id, file, body, finished }) {
  const extras = body.match(/<Optional\b[\s\S]*?<\/Optional>/g) ?? [];
  const words = countWords(extras.reduce((text, extra) => text.replace(extra, ''), body));
  const longest = Math.max(0, ...extras.map(countWords));
  if (extras.length > OPTIONAL_MAX || longest > OPTIONAL_WORDS_MAX)
    error(
      'optional',
      id,
      file,
      null,
      `The page has ${extras.length} <Optional> section(s), the longest of about ${longest} words.`,
      `At most ${OPTIONAL_MAX} a page and ${OPTIONAL_WORDS_MAX} words each. A bigger topic is an optional lesson.`,
    );
  if (words < WORDS_MIN || words > WORDS_MAX) {
    const message = `The page has about ${words} words of prose; the range is ${WORDS_MIN} to ${WORDS_MAX}.`;
    if (finished)
      error(
        'word-count',
        id,
        file,
        null,
        message,
        words < WORDS_MIN
          ? 'The lesson is too thin to teach its idea. Deepen "Intuition" and "Inside" with a worked example in small numbers.'
          : 'One idea per lesson. Cut, or move material to the lesson it belongs to and link there.',
      );
    else if (words > WORDS_MAX)
      warn('word-count', id, file, null, message, 'One idea per lesson. Cut, or split.');
  }
}

/** Exercises: warnings, because lessons finished before they existed are catching up. */
function checkPractice({ id, lesson, file, body, finished }) {
  if (finished && exists('web/src/kit/exercises/Predict.svelte')) {
    const components = walk(`web/src/lessons/${id}`).filter((f) => f.endsWith('.svelte'));
    if (
      !/<(Predict|OrderSteps|FillCode)\b/.test(body) &&
      !components.some((f) => /<Goal\b/.test(read(f)))
    )
      warn(
        'hands-on',
        id,
        file,
        null,
        'The page has no hands-on exercise, only quizzes.',
        'Add at least one of Predict, OrderSteps or FillCode (from \'@kit\', with client:visible), or a Goal inside a piece. Examples: /kit/, group "Exercises".',
      );
    // The module test leaves optional lessons out.
    if (!lesson.optional && !exists(`web/src/lessons/${id}/questions.ts`))
      warn(
        'hands-on',
        id,
        file,
        null,
        'The lesson adds no questions to the module test.',
        `Create web/src/lessons/${id}/questions.ts with two or three questions, like the reference lesson's.`,
      );
  }
}

/** Lesson ids and links in the body. */
function checkLinks({ id, file, body, bodyLine, prose }) {
  for (const match of body.matchAll(LESSON_ID_ANYWHERE)) {
    const mentioned = match[0];
    const line = bodyLine + lineAt(body, match.index) - 1;
    if (!lessonsById.has(mentioned)) {
      error(
        'lesson-links',
        id,
        file,
        line,
        `"${mentioned}" is not a lesson id from curriculum.json.`,
        'Check the id with `pnpm new:lesson --list`.',
      );
    }
  }
  // Links between lessons go through LessonLink, which stays plain text until the target is published.
  scan(
    body,
    /href=\{\s*lessonHref\([^)]*\)\s*\}|\]\(\s*\.\.\/[a-z0-9-]+\/[^)\s]*\)/g,
    'lesson-links',
    (match, line) => {
      warn(
        'lesson-links',
        id,
        file,
        bodyLine + line - 1,
        `${match[0].replace(/^\]/, '')} links to another lesson directly.`,
        'Use <LessonLink id="m04_transformer/l02_self_attention">text</LessonLink> from \'@kit/prose\'. A direct link is dead in production while its target is a draft.',
      );
    },
  );
  // Markdown links must not hard-code site paths: the base path would be missing.
  scan(prose.replace(/ +/g, ' ') && body, /\]\(\s*(\/[^)\s]*)/g, 'base-path', (match, line) => {
    error(
      'base-path',
      id,
      file,
      bodyLine + line - 1,
      `The link "${match[1]}" is a hard-coded absolute path.`,
      "The site is served under a base path, so this link would break. Link to a lesson with the kit's lesson link component (see the reference lesson), and to other pages with href() from @core/paths.",
    );
  });
  scan(body, /\b(?:href|src|poster)\s*=\s*(["'])(\/[^"']*)\1/g, 'base-path', (match, line) => {
    error(
      'base-path',
      id,
      file,
      bodyLine + line - 1,
      `${match[0].split('=')[0].trim()}="${match[2]}" is a hard-coded absolute path.`,
      'Use href(), asset(), dataUrl() or mediaUrl() from @core/paths so the base path is added.',
    );
  });
}

/** A finished page needs its Python side. */
function checkPythonSide({ id, file, finished }) {
  if (finished && !NO_PYTHON.has(id)) {
    if (!isDir(`lessons/${id}`))
      error(
        'page-python',
        id,
        file,
        1,
        `The page is marked "${statusOf(id)}" but lessons/${id}/ does not exist.`,
        `Every lesson has runnable code. Run \`pnpm new:lesson ${id} --python\`.`,
      );
  }
}
