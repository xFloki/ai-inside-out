/**
 * Pure helpers for FillCode: reading the blanks out of a piece of code and deciding
 * whether what the learner typed is one of the accepted answers.
 *
 *   parseFill('w = {{1}}  # update', 'python')
 *     → [[{ kind: 'text', text: 'w = ' }, { kind: 'blank', index: 0 },
 *         { kind: 'text', text: '  ' }, { kind: 'comment', text: '# update' }]]
 *   matchesAnswer('w-lr*dw', ['w - lr * dw'])   → true
 *
 * A blank is written `{{1}}`, `{{2}}`, … in the code, numbered from 1 in the order of the
 * `blanks` array. Nothing else in the code is interpreted, so `{x}` and `{{x}}` in an
 * f-string stay as typed.
 */

export interface FillBlank {
  /** Accepted answers. Compared after `normalizeAnswer`, so list each real variant once. */
  accept: string[];
  /** Shown when this blank is checked and wrong. `Backticks` become inline code. */
  hint?: string;
  /** Width of the field in characters. Default: the longest accepted answer plus 2. */
  width?: number;
}

export type FillSegment =
  | { kind: 'text'; text: string }
  | { kind: 'comment'; text: string }
  /** `index` counts from 0: `{{1}}` is index 0. */
  | { kind: 'blank'; index: number };

const PLACEHOLDER = /\{\{\s*(\d+)\s*\}\}/g;

const HASH = ['python', 'py', 'bash', 'sh', 'shell', 'zsh', 'yaml', 'yml', 'toml', 'ruby', 'r'];
const SLASHES = ['js', 'javascript', 'ts', 'typescript', 'jsx', 'tsx', 'c', 'cpp', 'java', 'go'];

/** What starts a comment that runs to the end of the line in `lang`, or null if unknown. */
export function commentMarker(lang: string): string | null {
  const name = lang.trim().toLowerCase();
  if (HASH.includes(name)) return '#';
  if (SLASHES.includes(name) || name === 'rust' || name === 'swift') return '//';
  if (name === 'sql') return '--';
  return null;
}

/** Drops empty lines at both ends and the indentation every line shares (MDX indents props). */
export function tidyCode(code: string): string {
  const lines = code.replace(/\r\n?/g, '\n').split('\n');
  while (lines.length && lines[0].trim() === '') lines.shift();
  while (lines.length && lines[lines.length - 1].trim() === '') lines.pop();
  const indents = lines.filter((l) => l.trim() !== '').map((l) => l.match(/^[ \t]*/)![0].length);
  const shared = indents.length ? Math.min(...indents) : 0;
  return lines.map((l) => l.slice(shared).trimEnd()).join('\n');
}

/** Where the comment starts on a line, ignoring markers inside quotes. -1 if there is none. */
function commentStart(line: string, marker: string | null): number {
  if (!marker) return -1;
  let quote: string | null = null;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (quote) {
      if (ch === '\\') i++;
      else if (ch === quote) quote = null;
    } else if (ch === '"' || ch === "'") {
      quote = ch;
    } else if (line.startsWith(marker, i)) {
      return i;
    }
  }
  return -1;
}

/** The code as lines of segments: plain text, comments and blanks. */
export function parseFill(code: string, lang = 'python'): FillSegment[][] {
  const marker = commentMarker(lang);
  return tidyCode(code)
    .split('\n')
    .map((line) => {
      const at = commentStart(line, marker);
      const source = at < 0 ? line : line.slice(0, at);
      const segments: FillSegment[] = [];
      let last = 0;
      for (const match of source.matchAll(PLACEHOLDER)) {
        if (match.index > last)
          segments.push({ kind: 'text', text: source.slice(last, match.index) });
        segments.push({ kind: 'blank', index: Number(match[1]) - 1 });
        last = match.index + match[0].length;
      }
      if (last < source.length) segments.push({ kind: 'text', text: source.slice(last) });
      if (at >= 0) segments.push({ kind: 'comment', text: line.slice(at) });
      return segments;
    });
}

/**
 * What is wrong with a `code` / `blanks` pair, as a sentence for the author, or null when
 * it is fine: every `{{n}}` from 1 to `blanks.length` appears exactly once, outside
 * comments, and every blank has at least one accepted answer.
 */
export function fillProblem(code: string, blanks: FillBlank[], lang = 'python'): string | null {
  if (!Array.isArray(blanks) || blanks.length === 0) return '`blanks` is empty.';
  const seen = new Array<number>(blanks.length).fill(0);
  for (const line of parseFill(code, lang)) {
    for (const segment of line) {
      if (segment.kind !== 'blank') continue;
      if (segment.index < 0 || segment.index >= blanks.length) {
        return `the code has {{${segment.index + 1}}} but \`blanks\` has ${blanks.length} entries.`;
      }
      seen[segment.index]++;
    }
  }
  for (let i = 0; i < blanks.length; i++) {
    if (seen[i] === 0) return `{{${i + 1}}} is missing from the code (or sits inside a comment).`;
    if (seen[i] > 1) return `{{${i + 1}}} appears ${seen[i]} times in the code; use it once.`;
    const accept = blanks[i]?.accept;
    if (!Array.isArray(accept) || !accept.some((a) => normalizeAnswer(a) !== '')) {
      return `blank ${i + 1} has no accepted answer.`;
    }
  }
  return null;
}

const STRING_LITERAL = /("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')/;

/**
 * The form in which answers are compared. Case is kept, because this is code.
 *
 * - leading and trailing whitespace is dropped, runs of whitespace become one space;
 * - a space next to an operator, a comma or a bracket is dropped: `w - lr * dw` and
 *   `w-lr*dw` are the same answer, `not x` and `notx` are not;
 * - string literals are left as typed, except that `'a'` and `"a"` are the same.
 */
export function normalizeAnswer(text: string): string {
  return text
    .trim()
    .split(STRING_LITERAL)
    .map((part, i) => {
      if (i % 2 === 1) {
        const inner = part.slice(1, -1);
        return part[0] === "'" && !inner.includes('"') && !inner.includes('\\')
          ? `"${inner}"`
          : part;
      }
      return part
        .replace(/\s+/g, ' ')
        .replace(/ ?([^\p{L}\p{N}_ ]) ?/gu, '$1')
        .trim();
    })
    .join('');
}

const INT = /^[+-]?\d[\d_]*$/;
const FLOAT = /^[+-]?(?:\d[\d_]*\.[\d_]*|\.\d[\d_]*|\d[\d_]*(?=e))(?:e[+-]?\d+)?$/i;

/** The value of a number literal and whether it is an integer literal; null for anything else. */
function numberLiteral(text: string): { value: number; int: boolean } | null {
  const int = INT.test(text);
  if (!int && !FLOAT.test(text)) return null;
  const value = Number(text.replace(/_/g, ''));
  return Number.isFinite(value) ? { value, int } : null;
}

/** `(a-b)` → `a-b`. Tuples such as `(n,)`, single names and `(a)*(b)` stay as they are. */
function withoutOuterParens(text: string): string {
  if (!text.startsWith('(') || !text.endsWith(')')) return text;
  const inner = text.slice(1, -1);
  let depth = 0;
  let operator = false;
  for (const [i, part] of inner.split(STRING_LITERAL).entries()) {
    if (i % 2 === 1) continue;
    for (const ch of part) {
      if ('([{'.includes(ch)) depth++;
      else if (')]}'.includes(ch)) depth--;
      else if (depth === 0 && ch === ',') return text;
      else if (/[^\p{L}\p{N}_ ]/u.test(ch)) operator = true;
      if (depth < 0) return text;
    }
  }
  return depth === 0 && operator ? inner : text;
}

/**
 * True when `value` is one of the accepted answers. Besides the normalization above, two
 * number literals of the same type match by value: `0.10`, `.1` and `1e-1` are all `0.1`,
 * and `1_000` is `1000`. One pair of parentheses around the whole answer is ignored, except
 * around a tuple. An integer never matches a float (`range(50.0)` is an error).
 */
export function matchesAnswer(value: string, accept: string[]): boolean {
  const typed = withoutOuterParens(normalizeAnswer(value));
  if (typed === '') return false;
  const typedNumber = numberLiteral(typed);
  return accept.some((answer) => {
    const wanted = normalizeAnswer(answer);
    if (wanted === '') return false;
    if (wanted === typed || wanted === normalizeAnswer(value)) return true;
    if (!typedNumber) return false;
    const wantedNumber = numberLiteral(wanted);
    return (
      wantedNumber !== null &&
      wantedNumber.int === typedNumber.int &&
      wantedNumber.value === typedNumber.value
    );
  });
}

/** How wide the field of a blank is, in characters. */
export function blankWidth(blank: FillBlank): number {
  if (typeof blank.width === 'number' && blank.width > 0) return Math.round(blank.width);
  const longest = Math.max(1, ...blank.accept.map((a) => a.trim().length));
  return longest + 2;
}

/** The code with every blank replaced by its value: what the learner has written so far. */
export function fillIn(code: string, values: string[]): string {
  return tidyCode(code).replace(PLACEHOLDER, (_, n: string) => values[Number(n) - 1] ?? '');
}

/**
 * A short piece of code that tells a learner which blank is meant: the line the blank is
 * on, with every blank drawn as `___` and without its comment. Long lines keep the part
 * around the blank.
 */
export function blankContext(lines: FillSegment[][], index: number, max = 32): string {
  const line = lines.find((l) => l.some((s) => s.kind === 'blank' && s.index === index));
  if (!line) return '';
  let before = '';
  let after = '';
  let found = false;
  for (const segment of line) {
    if (segment.kind === 'comment') continue;
    if (segment.kind === 'blank' && segment.index === index) {
      found = true;
      continue;
    }
    const text = segment.kind === 'blank' ? '___' : segment.text;
    if (found) after += text;
    else before += text;
  }
  before = before.trimStart();
  after = after.trimEnd();
  const room = Math.max(0, max - 3);
  if (before.length + after.length > room) {
    const keepAfter = Math.min(after.length, Math.max(0, room - before.length), 8);
    if (after.length > keepAfter) after = `${after.slice(0, keepAfter).trimEnd()}…`;
    const keepBefore = Math.max(8, room - keepAfter);
    if (before.length > keepBefore)
      before = `…${before.slice(before.length - keepBefore).trimStart()}`;
  }
  return `${before}___${after}`;
}
