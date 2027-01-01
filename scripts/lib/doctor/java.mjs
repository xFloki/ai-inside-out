// Rules for Java lessons (module 14), which are modules of one Maven reactor.

import { checkScaffoldTodos } from './prose.mjs';
import { exists, git, lessonsById, read, walk } from './repo.mjs';
import { error } from './report.mjs';

export const isJava = (id) => lessonsById.get(id)?.language === 'java';
/** The file that writes a lesson's data: export.py, or the Export class of a Java lesson. */
export function exporterOf(id) {
  const dir = `lessons/${id}`;
  if (!isJava(id)) return exists(`${dir}/export.py`) ? `${dir}/export.py` : null;
  return walk(dir).find((f) => /\/src\/main\/java\/.*\/Export\w*\.java$/.test(f)) ?? null;
}

export function checkJava(id) {
  const dir = `lessons/${id}`;
  const moduleDir = `lessons/${id.split('/')[0]}`;
  const lessonFolder = id.split('/')[1];
  const names = walk(dir).map((f) => f.slice(dir.length + 1));
  const problem = (file, message, fix) => error('java-structure', id, file, null, message, fix);

  if (!exists(`${moduleDir}/pom.xml`))
    problem(
      moduleDir,
      'The Java module has no parent pom.xml.',
      'Java lessons are modules of one Maven reactor. See lessons/AGENTS.md, "Java lessons".',
    );
  else if (!read(`${moduleDir}/pom.xml`).includes(`<module>${lessonFolder}</module>`))
    problem(
      `${moduleDir}/pom.xml`,
      `The parent pom does not list <module>${lessonFolder}</module>, so Maven never builds or tests this lesson.`,
      `Add <module>${lessonFolder}</module> to the <modules> of ${moduleDir}/pom.xml.`,
    );
  if (!names.includes('pom.xml'))
    problem(
      dir,
      'Missing pom.xml.',
      `Run \`pnpm new:lesson ${id} --python\` (it creates the Java files for a Java lesson and adds missing ones only).`,
    );
  const main = names.filter((n) => n.startsWith('src/main/java/') && n.endsWith('.java'));
  const tests = names.filter((n) => n.startsWith('src/test/java/') && /Test\.java$/.test(n));
  if (main.length && tests.length === 0)
    problem(
      dir,
      'The lesson has code but no *Test.java under src/test/java.',
      'Add a JUnit test that checks something a learner could verify by hand. Tests run offline: use a scripted model, never a real API.',
    );
  for (const name of names) {
    if (name.endsWith('.py'))
      problem(
        `${dir}/${name}`,
        'A Java lesson has no Python files.',
        'Write the export as an Export class that calls aiinsideout.common.DataExport, and remove this file.',
      );
    if (name.endsWith('.class') || name.endsWith('.jar'))
      problem(
        `${dir}/${name}`,
        'Compiled output is committed.',
        'Remove it; build output is never committed.',
      );
  }
  let tracked = '';
  try {
    tracked = git('ls-files', '--', `${dir}/target`);
  } catch {
    // not a git checkout (the doctor's own fixtures): nothing can be committed
  }
  if (tracked)
    problem(`${dir}/target`, 'target/ is committed.', `Run \`git rm -r --cached ${dir}/target\`.`);
  for (const name of [...main, ...tests])
    checkScaffoldTodos(id, `${dir}/${name}`, read(`${dir}/${name}`));
}
