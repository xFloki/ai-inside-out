// The command line of the lesson doctor. The process checks one checkout once, so the options are
// read when this module loads and every other module imports them.

import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { RULES } from './rules.mjs';

export function usage(message) {
  console.error(
    `check-lessons: ${message}\nSee the header of scripts/check-lessons.mjs for usage.`,
  );
  process.exit(2);
}

const argv = process.argv.slice(2);
export const options = {
  lessons: [],
  block: null,
  base: null,
  root: null,
  quiet: false,
  files: null,
  changed: null,
};
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--block') options.block = argv[++i];
  else if (a === '--base') options.base = argv[++i];
  else if (a === '--root') options.root = argv[++i];
  else if (a === '--quiet') options.quiet = true;
  else if (a === '--changed')
    ((options.changed = argv.slice(i + 1).filter((f) => !f.startsWith('-'))), (i = argv.length));
  else if (a === '--files')
    ((options.files = argv.slice(i + 1).filter((f) => !f.startsWith('-'))), (i = argv.length));
  else if (a === '--rules') {
    for (const [rule, text] of Object.entries(RULES)) console.log(`${rule.padEnd(18)} ${text}`);
    process.exit(0);
  } else if (a.startsWith('-')) usage(`unknown option ${a}`);
  else
    options.lessons.push(
      a
        .replace(/\\/g, '/')
        .replace(/^(\.\/)?lessons\//, '')
        .replace(/\.mdx$/, '')
        .replace(/\/+$/, ''),
    );
}

export const ROOT = path.resolve(
  options.root ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..'),
);
