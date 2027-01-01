// What the rules found: collecting it, the opt-out comment, and printing it.

import { options } from './options.mjs';
import { RULES } from './rules.mjs';

const findings = [];

function report(severity, rule, lesson, file, line, message, fix) {
  if (!(rule in RULES)) throw new Error(`doctor bug: unknown rule ${rule}`);
  findings.push({ severity, rule, lesson, file, line, message, fix });
}
export const error = (rule, lesson, file, line, message, fix) =>
  report('error', rule, lesson, file, line, message, fix);
export const warn = (rule, lesson, file, line, message, fix) =>
  report('warning', rule, lesson, file, line, message, fix);

/** Line number (1-based) of a character offset. */
export function lineAt(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i++) if (text.charCodeAt(i) === 10) line++;
  return line;
}

/** True when the line, or the line above it, carries `doctor-allow <rule>: <reason>`. */
function allowed(lines, lineNumber, rule) {
  const pattern = new RegExp(`doctor-allow\\s+${rule}\\s*:\\s*\\S`);
  return pattern.test(lines[lineNumber - 1] ?? '') || pattern.test(lines[lineNumber - 2] ?? '');
}

/** Runs a global regex over text and calls back with (match, lineNumber) for lines not opted out. */
export function scan(text, regex, rule, callback) {
  const lines = text.split('\n');
  for (const match of text.matchAll(regex)) {
    const line = lineAt(text, match.index);
    if (!allowed(lines, line, rule)) callback(match, line);
  }
}

/** Prints every finding, grouped by lesson. False when there is an error. */
export function printReport(lessonCount) {
  const color =
    process.stdout.isTTY || process.env.FORCE_COLOR
      ? (code, s) => `\x1b[${code}m${s}\x1b[0m`
      : (code, s) => s;
  const errors = findings.filter((f) => f.severity === 'error');
  const warnings = findings.filter((f) => f.severity === 'warning');
  const shown = options.quiet ? errors : findings;

  const groups = new Map();
  for (const finding of shown) {
    const key = finding.lesson ?? '(repository)';
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(finding);
  }
  for (const [group, items] of groups) {
    console.log(`\n${color(1, group)}`);
    const fixesShown = new Set();
    for (const f of items) {
      const where = f.file ? `${f.file}${f.line ? `:${f.line}` : ''}` : '';
      const mark = f.severity === 'error' ? color(31, '✖ error  ') : color(33, '▲ warning');
      console.log(`  ${mark} ${color(2, `[${f.rule}]`)} ${where}`);
      console.log(`      ${f.message}`);
      const fixKey = `${f.rule}\n${f.fix}`;
      if (f.fix && !fixesShown.has(fixKey)) console.log(`      ${color(36, 'fix:')} ${f.fix}`);
      else if (f.fix) console.log(`      ${color(36, 'fix:')} same as above`);
      fixesShown.add(fixKey);
    }
  }

  const checked = `${lessonCount} lesson${lessonCount === 1 ? '' : 's'}`;
  if (errors.length) {
    console.log(
      `\n${color(31, `Lesson doctor: ${errors.length} error(s)`)}, ${warnings.length} warning(s) in ${checked}.`,
    );
    return false;
  }
  console.log(
    `\n${color(32, 'Lesson doctor: no errors')}${warnings.length ? `, ${warnings.length} warning(s)` : ''} in ${checked}.`,
  );
  return true;
}
