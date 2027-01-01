// What lesson web code may import: itself, its module's _shared, the kit and @core.

import path from 'node:path';
import { error, scan } from './report.mjs';

export function checkWebImports(id, file, text, firstLine = 1) {
  const [moduleId] = id.split('/');
  const ownAlias = `@lessons/${id}`;
  const sharedAlias = `@lessons/${moduleId}/_shared`;
  const ownDir = `web/src/lessons/${id}`;
  const sharedDir = `web/src/lessons/${moduleId}/_shared`;
  const fix = `Lesson code may import: its own folder (${ownAlias}/…), its module's shared folder (${sharedAlias}/…), the kit (@kit/…), @core/…, the base of the 3D games (@/games/…) and npm packages. If another lesson has what you need, copy the small part, or list it under "Kit candidates" in your status file.`;
  const importPattern =
    /(?:^|[\s;])(?:import|export)\s+(?:[^'"`;]*?\sfrom\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)/g;
  scan(text, importPattern, 'cross-imports', (match, line) => {
    const specifier = match[1] ?? match[2];
    const at = firstLine + line - 1;
    if (specifier.startsWith('@lessons/')) {
      const ok =
        specifier === ownAlias ||
        specifier.startsWith(`${ownAlias}/`) ||
        specifier === sharedAlias ||
        specifier.startsWith(`${sharedAlias}/`);
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `Imports "${specifier}", which belongs to another lesson or module.`,
          fix,
        );
    } else if (specifier.startsWith('@/')) {
      const target = `web/src/${specifier.slice(2)}`;
      const ok = [
        ownDir,
        sharedDir,
        'web/src/kit',
        'web/src/lib/core',
        'web/src/styles',
        'web/src/games',
      ].some((allowed) => target === allowed || target.startsWith(`${allowed}/`));
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `Imports "${specifier}", which is outside what a lesson may use.`,
          fix,
        );
    } else if (specifier.startsWith('.')) {
      const target = path.posix.normalize(`${path.posix.dirname(file)}/${specifier}`);
      const ok = [ownDir, sharedDir, 'web/src/kit', 'web/src/lib/core'].some(
        (allowed) => target === allowed || target.startsWith(`${allowed}/`),
      );
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `The relative import "${specifier}" leaves the lesson folder (it resolves to ${target}).`,
          `${fix} Prefer the aliases over long relative paths.`,
        );
    }
  });
}
