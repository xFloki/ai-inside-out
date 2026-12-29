/**
 * The site's port of lessons/m07_rag/l02_text_from_files/repair.py, so that the page can apply
 * any combination of repairs while you play. reading.test.ts compares it with Python's output.
 */
export const LESSON = 'm07_rag/l02_text_from_files';

/** text, left edge, baseline, right edge, font size, 1 if header or footer. In points, from the top left. */
export type RawWord = [string, number, number, number, number, number];

export interface Word {
  text: string;
  x: number;
  y: number;
  right: number;
  size: number;
  furniture: boolean;
}

export interface PageData {
  id: 'columns' | 'table';
  title: string;
  number: number;
  words: RawWord[];
  expected: { across: string[]; columns: string[]; joined: string[]; table?: string[] };
}

export interface PagesFile {
  width: number;
  height: number;
  pages: PageData[];
  questions: { id: string; question: string; evidence: string }[];
}

export interface Answer {
  text: string;
  right: boolean;
}

export interface ScoresFile {
  n_questions: number;
  readings: { id: string; chunks: number; intact: number; top3: number; page: number }[];
  model: string;
  recorded: string;
  right: { across: number; headings: number };
  answers: { id: string; question: string; across: Answer; headings: Answer }[];
}

export interface Line {
  text: string;
  words: Word[];
  x: number;
  y: number;
  right: number;
  size: number;
}

/** A block of output text and the printed lines it was made from. */
export interface Block {
  text: string;
  size: number;
  from: Line[];
}

export type Order = 'across' | 'columns' | 'rows';

export interface Repairs {
  order: Order;
  furniture: boolean;
  join: boolean;
  headings: boolean;
}

export const toWords = (raw: readonly RawWord[]): Word[] =>
  raw.map(([text, x, y, right, size, furniture]) => ({
    text,
    x,
    y,
    right,
    size,
    furniture: furniture === 1,
  }));

/** Words on the same baseline make a line, from the top of the page to the bottom. */
export function toLines(words: readonly Word[]): Line[] {
  const rows = new Map<number, Word[]>();
  for (const word of words) {
    const key = Math.round(word.y * 10);
    rows.set(key, [...(rows.get(key) ?? []), word]);
  }
  return [...rows.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([, unsorted]) => {
      const row = unsorted.sort((a, b) => a.x - b.x);
      let text = row[0].text;
      for (let i = 1; i < row.length; i++) {
        const touching = row[i].x - row[i - 1].right < 0.1 * row[i - 1].size;
        text += (touching ? '' : ' ') + row[i].text;
      }
      return {
        text,
        words: row,
        x: row[0].x,
        y: row[0].y,
        right: row[row.length - 1].right,
        size: Math.max(...row.map((word) => word.size)),
      };
    });
}

function mostCommon(values: readonly number[]): number {
  const counts = new Map<number, number>();
  for (const value of values) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts.entries()].reduce((best, entry) => (entry[1] > best[1] ? entry : best))[0];
}

/** The middle of every empty vertical band that no word of the running text crosses. */
export function gaps(words: readonly Word[], minWidth = 8): number[] {
  const body = mostCommon(words.map((word) => word.size));
  const spans = words
    .filter((word) => word.size === body)
    .map((word) => [word.x, word.right])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const found: number[] = [];
  let reach = spans[0][1];
  for (const [left, right] of spans) {
    if (left - reach >= minWidth) found.push((reach + left) / 2);
    reach = Math.max(reach, right);
  }
  return found;
}

/** The words of each band between the gaps, the title left out. */
function bands(words: readonly Word[]): { title: Word[]; columns: Word[][] } {
  const largest = Math.max(...words.map((word) => word.size));
  const rest = words.filter((word) => word.size !== largest);
  const edges = [0, ...gaps(rest), Infinity];
  return {
    title: words.filter((word) => word.size === largest),
    columns: edges
      .slice(0, -1)
      .map((left, i) => rest.filter((word) => word.x >= left && word.x < edges[i + 1])),
  };
}

/** The page title first, then every column from top to bottom, left to right. */
export function byColumn(words: readonly Word[]): Line[] {
  const { title, columns } = bands(words);
  return [title, ...columns].flatMap(toLines);
}

/** Join two lines; drop the hyphen the printer added, keep one that belongs to the word. */
export function joinHyphen(left: string, right: string, compounds: ReadonlySet<string>): string {
  if (!left.endsWith('-')) return `${left} ${right}`;
  const compound = left.split(' ').at(-1)! + right.split(' ')[0].replace(/^[.,:;]+|[.,:;]+$/g, '');
  const keep = compounds.has(compound) || !/^\p{Ll}/u.test(right);
  return keep ? left + right : left.slice(0, -1) + right;
}

/** Merge the lines of a paragraph. A larger step down, or another size, starts a new one. */
export function joinLines(lines: readonly Line[], compounds: ReadonlySet<string>): Block[] {
  const blocks: Block[] = [];
  lines.forEach((line, i) => {
    const previous = lines[i - 1];
    const step = previous ? line.y - previous.y : 0;
    const goesOn = step < 0 && !/[.!?]$/.test(previous.text);
    if (previous?.size === line.size && ((step > 0 && step < 1.45 * line.size) || goesOn)) {
      const block = blocks[blocks.length - 1];
      block.text = joinHyphen(block.text, line.text, compounds);
      block.from.push(line);
    } else blocks.push({ text: line.text, size: line.size, from: [line] });
  });
  return blocks;
}

/** The empty bands read as cell borders. A new row starts where the first column has text. */
export function byRow(words: readonly Word[]): Block[] {
  const { title, columns } = bands(words);
  const lines = columns.map(toLines);
  const starts = [...lines[0].map((line) => line.y), Infinity];
  const rows = starts.slice(0, -1).map((top, i) => {
    const cells = lines.map((column) =>
      column.filter((line) => line.y >= top && line.y < starts[i + 1]),
    );
    const text = cells.map((cell) => cell.map((line) => line.text).join(' ')).join(' | ');
    return { text: `| ${text} |`, size: lines[0][0].size, from: cells.flat() };
  });
  return [
    ...toLines(title).map((line) => ({ text: line.text, size: line.size, from: [line] })),
    ...rows,
  ];
}

/** Words written with a hyphen inside a line, such as "kilowatt-hours". */
export function findCompounds(words: readonly Word[]): Set<string> {
  const text = byColumn(words)
    .map((line) => line.text)
    .join(' ');
  return new Set(text.match(/\w+-\w[\w-]*/g) ?? []);
}

/** The page as text, block by block, after the chosen repairs. */
export function read(all: readonly Word[], repairs: Repairs): Block[] {
  const words = repairs.furniture ? all.filter((word) => !word.furniture) : all;
  let blocks: Block[];
  if (repairs.order === 'rows') {
    const body = byRow(all.filter((word) => !word.furniture));
    const around = toLines(words.filter((word) => word.furniture)).map((line) => ({
      text: line.text,
      size: line.size,
      from: [line],
    }));
    // The header is above everything and the footer below.
    blocks = [
      ...around.filter((block) => block.from[0].y < body[0].from[0].y),
      ...body,
      ...around.filter((block) => block.from[0].y > body[0].from[0].y),
    ];
  } else {
    const furniture = toLines(words.filter((word) => word.furniture));
    const lines =
      repairs.order === 'across'
        ? toLines(words)
        : [
            ...furniture.filter((line) => line.y < 40),
            ...byColumn(words.filter((word) => !word.furniture)),
            ...furniture.filter((line) => line.y >= 40),
          ];
    blocks = repairs.join
      ? joinLines(lines, findCompounds(all.filter((word) => !word.furniture)))
      : lines.map((line) => ({ text: line.text, size: line.size, from: [line] }));
  }
  if (!repairs.headings) return blocks;
  const body = mostCommon(all.map((word) => word.size));
  const larger = [...new Set(blocks.map((block) => block.size).filter((size) => size > body))].sort(
    (a, b) => b - a,
  );
  return blocks.map((block) => {
    const level = larger.indexOf(block.size) + 1;
    return level > 0 ? { ...block, text: `${'#'.repeat(level)} ${block.text}` } : block;
  });
}

/** Where a quote sits in the running text of the blocks: a range per block, or null if broken. */
export function findQuote(
  blocks: readonly Block[],
  quote: string,
): Map<number, [number, number]> | null {
  const text = blocks.map((block) => block.text).join(' ');
  const at = text.indexOf(quote);
  if (at < 0) return null;
  const found = new Map<number, [number, number]>();
  let start = 0;
  blocks.forEach((block, i) => {
    const from = Math.max(at, start);
    const to = Math.min(at + quote.length, start + block.text.length);
    if (from < to) found.set(i, [from - start, to - start]);
    start += block.text.length + 1;
  });
  return found;
}

const letters = (text: string) => text.replace(/[\s|#-]/g, '');

/** The words of the page that make up a quote, wherever a reading puts them. */
export function quoteWords(all: readonly Word[], quote: string): Set<Word> {
  const words = byColumn(all.filter((word) => !word.furniture)).flatMap((line) => line.words);
  const start = words
    .map((word) => letters(word.text))
    .join('')
    .indexOf(letters(quote));
  const found = new Set<Word>();
  if (start < 0) return found;
  const end = start + letters(quote).length;
  let at = 0;
  for (const word of words) {
    const next = at + letters(word.text).length;
    if (next > start && at < end) found.add(word);
    at = next;
  }
  return found;
}

/** Cut the text of a block where it enters or leaves the marked words. */
export function segments(block: Block, marked: ReadonlySet<Word>): { text: string; on: boolean }[] {
  const flags = block.from
    .flatMap((line) => line.words)
    .flatMap((word) => Array<boolean>(letters(word.text).length).fill(marked.has(word)));
  const out: { text: string; on: boolean }[] = [];
  let at = 0;
  for (const char of block.text) {
    const isLetter = letters(char) !== '';
    // A space or a hyphen is marked when the letters on both sides of it are.
    const on = isLetter ? flags[at] : Boolean(flags[at - 1] && flags[at]);
    if (isLetter) at++;
    if (out.at(-1)?.on === on) out[out.length - 1].text += char;
    else out.push({ text: char, on });
  }
  return out;
}
