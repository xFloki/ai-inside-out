// Lesson pages (MDX): where they are, their frontmatter and body, and their status.

import { lineAt } from './report.mjs';
import { exists, read } from './repo.mjs';

let YAML;
try {
  YAML = (await import('yaml')).default;
} catch {
  console.error(
    'check-lessons: the "yaml" package is missing. Run `pnpm install` at the repo root (or `pnpm run setup`).',
  );
  process.exit(2);
}

export const STATUSES = ['draft', 'ready', 'reviewed'];

export function pagePath(id) {
  return `web/src/content/lessons/${id}.mdx`;
}

/** Splits an MDX file into frontmatter (parsed) and body, with the body's first line number. */
function parsePage(id) {
  const file = pagePath(id);
  if (!exists(file)) return null;
  const text = read(file);
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(text);
  if (!match)
    return { file, text, data: null, body: text, bodyLine: 1, yamlError: 'no frontmatter block' };
  let data = null;
  let yamlError = null;
  try {
    data = YAML.parse(match[1]);
  } catch (e) {
    yamlError = e.message.split('\n')[0];
  }
  return {
    file,
    text,
    data,
    body: text.slice(match[0].length),
    bodyLine: lineAt(text, match[0].length),
    yamlError,
  };
}

const pageCache = new Map();
export function page(id) {
  if (!pageCache.has(id)) pageCache.set(id, parsePage(id));
  return pageCache.get(id);
}

/** 'draft' | 'ready' | 'reviewed' | null (no page yet). */
export function statusOf(id) {
  const p = page(id);
  if (!p) return null;
  const status = p.data?.status ?? 'draft';
  return STATUSES.includes(status) ? status : 'draft';
}
export const isFinished = (id) => ['ready', 'reviewed'].includes(statusOf(id));
