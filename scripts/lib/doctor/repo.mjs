// The checkout under examination: its files, its course map and its git history.

import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { ROOT, usage } from './options.mjs';

export const abs = (...parts) => path.join(ROOT, ...parts);
export const read = (relative) => readFileSync(abs(relative), 'utf8');
export const exists = (relative) => existsSync(abs(relative));
export const isDir = (relative) => exists(relative) && statSync(abs(relative)).isDirectory();

export function listDir(relative) {
  return isDir(relative) ? readdirSync(abs(relative)).sort() : [];
}

/** Every file under a folder, as repo-relative posix paths. Skips caches. */
export function walk(relative) {
  const out = [];
  for (const entry of listDir(relative)) {
    if (['__pycache__', 'node_modules', '.DS_Store', 'target'].includes(entry)) continue;
    const child = `${relative}/${entry}`;
    if (isDir(child)) out.push(...walk(child));
    else out.push(child);
  }
  return out;
}

if (!exists('curriculum.json')) usage(`no curriculum.json in ${ROOT}`);
export const curriculum = JSON.parse(read('curriculum.json'));
export const lessonsById = new Map();
export const moduleIds = new Set();
for (const module of curriculum.modules) {
  moduleIds.add(module.id);
  for (const lesson of module.lessons)
    lessonsById.set(lesson.id, { ...lesson, moduleId: module.id });
}
export const courseOrder = [...lessonsById.keys()];

export function discoverLessons() {
  const found = new Set();
  for (const module of listDir('lessons')) {
    if (!/^m\d{2}_/.test(module) || !isDir(`lessons/${module}`)) continue;
    for (const lesson of listDir(`lessons/${module}`)) {
      if (/^[lc]\d{2}_/.test(lesson) && isDir(`lessons/${module}/${lesson}`))
        found.add(`${module}/${lesson}`);
    }
  }
  for (const base of ['web/src/lessons', 'web/public/data', 'web/public/media']) {
    for (const module of listDir(base)) {
      if (!isDir(`${base}/${module}`)) continue;
      for (const lesson of listDir(`${base}/${module}`)) {
        if (/^[lc]\d{2}_/.test(lesson) && isDir(`${base}/${module}/${lesson}`))
          found.add(`${module}/${lesson}`);
      }
    }
  }
  for (const module of listDir('web/src/content/lessons')) {
    for (const file of listDir(`web/src/content/lessons/${module}`)) {
      if (file.endsWith('.mdx')) found.add(`${module}/${file.slice(0, -4)}`);
    }
  }
  return [...found].sort();
}

export function gitRaw(...args) {
  return execFileSync('git', args, {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  });
}
export const git = (...args) => gitRaw(...args).trim();
export function gitHas(ref) {
  try {
    git('rev-parse', '--verify', '--quiet', ref);
    return true;
  } catch {
    return false;
  }
}
