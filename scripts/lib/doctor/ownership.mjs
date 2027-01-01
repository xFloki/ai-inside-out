// The ownership rule: a branch changes only files that its block owns (docs/CONVENTIONS.md, section 3).

import { options, usage } from './options.mjs';
import { curriculum, git, gitHas, gitRaw, lessonsById } from './repo.mjs';
import { error, warn } from './report.mjs';

const TRUNK = 'origin/main';

// Paths a block owns beyond its lessons (docs/PLAN.md, section 8).
const EXTRA_OWNERSHIP = {
  B04: [
    /^web\/src\/lessons\/m04_transformer\/_shared\/gpt[^/]*$/,
    /^web\/src\/lessons\/m04_transformer\/_shared\/gpt\//,
  ],
  // B06 also keeps the shared files of module 15, whose first lesson belongs to another block.
  B06: [
    /^lessons\/common\/llm[^/]*\.py$/,
    /^lessons\/common\/test_llm[^/]*\.py$/,
    /^lessons\/m15_ai_engineering\/(README\.md|__init__\.py)$/,
  ],
  // The Java module is one Maven reactor: its parent pom and helper module belong to its block.
  B22: [/^lessons\/m14_java_ai\//],
  // FV is the visual layer (prose patterns, lesson shell, landing page). It shares web/ with FW;
  // the two threads agreed the file split between themselves.
  FV: [/^web\//, /^docs\/(DESIGN|PATTERNS)\.md$/, /^docs\/research\//],
};
// Blocks that own no lesson of their own.
const PLATFORM_BLOCKS = ['FV'];
// Commit subjects that may touch shared files (the "smallest fix" rule).
const SHARED_FIX = /^fix\((kit|harness|web|docs)\)!?: /;

function ownedBy(block) {
  const patterns = [new RegExp(`^docs/status/${block}\\.md$`), ...(EXTRA_OWNERSHIP[block] ?? [])];
  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  for (const [id, lesson] of lessonsById) {
    if (lesson.block !== block) continue;
    const e = escape(id);
    patterns.push(
      new RegExp(`^lessons/${e}/`),
      new RegExp(`^web/src/content/lessons/${e}\\.mdx$`),
      new RegExp(`^web/src/lessons/${e}/`),
      new RegExp(`^web/public/data/${e}/`),
      new RegExp(`^web/public/media/${e}/`),
    );
  }
  for (const module of curriculum.modules) {
    const owner =
      module.lessons.map((l) => l.block).find((b) => b !== 'FW') ?? module.lessons[0].block;
    if (owner !== block) continue;
    const e = escape(module.id);
    patterns.push(
      new RegExp(`^lessons/${e}/README\\.md$`),
      new RegExp(`^web/src/lessons/${e}/_shared/`),
    );
  }
  if (block === 'FW') {
    // FW and FV share the site and its docs (docs/CONVENTIONS.md, section 3).
    patterns.push(...EXTRA_OWNERSHIP.FV);
  }
  return patterns;
}

/** `blocks`: usually one; a thread that holds two passes both, as `--block B01,B17`. */
export function checkOwnership(blocks) {
  const block = blocks.join(' and ');
  const known = new Set([...[...lessonsById.values()].map((l) => l.block), ...PLATFORM_BLOCKS]);
  const stranger = blocks.find((b) => !known.has(b));
  if (stranger !== undefined)
    usage(
      `--block ${stranger}: no lesson in curriculum.json belongs to that block (known: ${[...known].sort().join(', ')})`,
    );
  if (options.changed) {
    // The caller (the integrator's merge tool) already knows which files a merge would change.
    const patterns = blocks.flatMap(ownedBy);
    for (const file of options.changed) {
      if (!patterns.some((p) => p.test(file))) {
        error(
          'ownership',
          null,
          file,
          null,
          `Block ${block} changed this file, but does not own it.`,
          `A block edits only its own lesson paths and docs/status/${blocks[0]}.md (docs/CONVENTIONS.md, section 3).`,
        );
      }
    }
    return;
  }
  const base = options.base ?? TRUNK;
  try {
    if (!options.base && !gitHas(TRUNK)) {
      warn(
        'ownership',
        null,
        null,
        null,
        `Could not find ${TRUNK} to compare against, so ownership was not checked.`,
        'Run `git fetch origin main`, or pass --base <ref>.',
      );
      return;
    }
    const mergeBase = git('merge-base', 'HEAD', base);
    const patterns = blocks.flatMap(ownedBy);
    const owns = (file) => patterns.some((p) => p.test(file));
    const outside = new Map(); // file -> where it was changed
    const exempt = new Map();

    const commits = git('log', '--no-merges', '--format=%H%x09%s', `${mergeBase}..HEAD`)
      .split('\n')
      .filter(Boolean);
    for (const entry of commits) {
      const [sha, subject] = entry.split('\t');
      const files = git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        .split('\n')
        .filter(Boolean);
      for (const file of files) {
        if (owns(file)) continue;
        if (SHARED_FIX.test(subject)) exempt.set(file, `${sha.slice(0, 7)} ${subject}`);
        else outside.set(file, `commit ${sha.slice(0, 7)} "${subject}"`);
      }
    }
    // Porcelain lines are "XY path" and X or Y may be a space, so this output must not be trimmed.
    const uncommitted = gitRaw('status', '--porcelain', '--untracked-files=all')
      .split('\n')
      .filter(Boolean)
      .map((l) => l.slice(3).split(' -> ').pop().replace(/^"|"$/g, ''));
    for (const file of uncommitted)
      if (!owns(file) && !outside.has(file)) outside.set(file, 'uncommitted change');

    // A file changed outside and later restored to the trunk's version is not a problem.
    for (const [file, where] of outside) {
      let unchanged = false;
      try {
        unchanged = git('diff', '--name-only', mergeBase, '--', file) === '';
      } catch {
        /* keep it as a finding */
      }
      if (unchanged && where !== 'uncommitted change') continue;
      const isLock = /(^|\/)(uv\.lock|pnpm-lock\.yaml)$/.test(file);
      error(
        'ownership',
        null,
        file,
        null,
        `Block ${block} changed this file (${where}), but does not own it.`,
        isLock
          ? `Lockfiles are committed by the integrator (uv.lock) or by FW (web/pnpm-lock.yaml). Restore it with \`git checkout ${base} -- ${file}\`. If you really added a dependency, say so under "Dependencies added" in docs/status/${blocks[0]}.md.`
          : `A block edits only its own lesson paths and docs/status/${blocks[0]}.md (docs/CONVENTIONS.md, section 3). Restore the file with \`git checkout ${base} -- ${file}\`, or, if a shared bug blocks you, put the smallest fix in a commit of its own whose subject starts with "fix(kit): " or "fix(harness): " and note it in your status file.`,
      );
    }
    for (const [file, where] of exempt) {
      warn(
        'ownership',
        null,
        file,
        null,
        `Shared file changed by a declared fix (${where}).`,
        `Make sure docs/status/${blocks[0]}.md lists it under "Shared files touched".`,
      );
    }
  } catch (e) {
    warn(
      'ownership',
      null,
      null,
      null,
      `Ownership could not be checked (${String(e.message).split('\n')[0]}).`,
      'Run inside the git checkout, with the trunk fetched.',
    );
  }
}
