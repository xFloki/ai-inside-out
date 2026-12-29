/**
 * Reads a bank statement from a file or from cells copied out of a spreadsheet. Banks agree on
 * nothing: commas, semicolons or tabs; 1,234.56 or 1.234,56; a few lines of address before the
 * table. So this guesses, and the page lets the person correct the guess.
 */
export interface Table {
  /** Names of the columns: from the header if there is one, "Column 1" and so on if not. */
  names: string[];
  rows: string[][];
}
export interface Columns {
  text: number;
  amount: number | null;
  /** Some banks write money in and money out in two columns. This is the one for money in. */
  moneyIn: number | null;
  date: number | null;
  /** A column this tool wrote before. Its values count as answers. */
  category: number | null;
  /** Who chose that category. Only the person's own choices are answers. */
  by: number | null;
}
export interface Entry {
  date: string;
  text: string;
  amount: number | null;
  /** An answer the person gave, found in the file, or null. */
  category: string | null;
}

/** Bytes of a file as text. Many banks still export in the old Windows encoding. */
export function decode(bytes: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    return new TextDecoder('windows-1252').decode(bytes);
  }
}

/** Cuts text into cells. Quoted cells may hold the separator, line breaks and doubled quotes. */
function cells(text: string, separator: string): string[][] {
  const rows: string[][] = [[]];
  let cell = '';
  let quoted = false;
  const end = () => {
    rows.at(-1)!.push(cell.trim());
    cell = '';
  };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') cell += text[i++];
      else quoted = false;
    } else if (c === '"' && !cell.trim()) {
      quoted = true;
      cell = '';
    } else if (c === separator) end();
    else if (c === '\n') {
      end();
      rows.push([]);
    } else cell += c;
  }
  end();
  return rows.filter((row) => row.some((c) => c));
}

const isDate = (c: string) => /^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}([ T].*)?$/.test(c);
const bare = (c: string) => c.replace(/[\s\u00a0'’]|[€$£]|EUR|USD|GBP/gi, '').replace('−', '-');
const isAmount = (c: string) => !isDate(c) && /^\(?[-+]?\d[\d.,]*-?\)?$/.test(bare(c));
const letters = (c: string) => (c.match(/\p{L}/gu) ?? []).length;
const share = (rows: string[][], i: number, test: (c: string) => boolean) => {
  const full = rows.map((r) => r[i] ?? '').filter(Boolean);
  return full.length ? full.filter(test).length / full.length : 0;
};

export function parseTable(raw: string): Table | null {
  const text = raw.replace(/^\ufeff/, '').replace(/\r\n?/g, '\n');
  // The right separator gives the most rows of one width, and more than one column.
  let best: { rows: string[][]; width: number; size: number } | null = null;
  for (const separator of ['\t', ';', ',', '|']) {
    const rows = cells(text, separator);
    const widths = new Map<number, number>();
    for (const r of rows) widths.set(r.length, (widths.get(r.length) ?? 0) + 1);
    for (const [width, times] of widths)
      if (width > 1 && (!best || times * width > best.size))
        best = { rows, width, size: times * width };
  }
  if (!best) return null;
  const { width } = best;
  const same = best.rows.filter((r) => r.length === width);
  const holdsData = (r: string[]) => r.some((c) => isDate(c) || isAmount(c));
  const first = same.findIndex(holdsData);
  if (first < 0) return null;
  const header = first > 0 ? same[first - 1] : null;
  return {
    names: Array.from({ length: width }, (_, i) => header?.[i] || `Column ${i + 1}`),
    rows: same.slice(first).filter(holdsData),
  };
}

const BY = 'sorted_by';
const MONEY_IN = /credit|abono|haber|deposit|paid in|money in/i;
const AMOUNT = /amount|importe|betrag|montant|importo|valor|value/i;
const CATEGORY = /^(category|categor[ií]a|kategorie|cat[ée]gorie)$/i;

/** The most likely job of each column. Null if no column holds text. */
export function guessColumns({ names, rows }: Table): Columns | null {
  const all = names.map((_, i) => i);
  const category = all.find((i) => CATEGORY.test(names[i])) ?? null;
  const by = names.indexOf(BY) < 0 ? null : names.indexOf(BY);
  const date = all.find((i) => share(rows, i, isDate) > 0.7) ?? null;
  const amounts = all.filter((i) => share(rows, i, isAmount) > 0.7 && i !== date);
  // The balance is a column of numbers too. It usually comes after the amount.
  let amount = amounts.find((i) => AMOUNT.test(names[i])) ?? amounts[0] ?? null;
  let moneyIn: number | null = null;
  const [a, b] = amounts;
  const filled = (i: number) => rows.filter((r) => r[i]).length;
  if (b !== undefined && filled(a) && filled(b) && rows.every((r) => !r[a] !== !r[b]))
    [amount, moneyIn] = MONEY_IN.test(names[a]) ? [b, a] : [a, b];
  const size = (i: number) => rows.reduce((sum, r) => sum + letters(r[i] ?? ''), 0) / rows.length;
  const text = all
    .filter((i) => i !== category && i !== by && i !== date && !amounts.includes(i))
    .sort((a, b) => size(b) - size(a))[0];
  if (text === undefined || size(text) < 2) return null;
  return { text, amount, moneyIn, date, category, by };
}

/** Reads the amounts of one column. All of them together show which mark is the decimal one. */
export function readAmounts(column: readonly string[]): (number | null)[] {
  const clean = column.map(bare);
  const comma = clean.some((c) => /,\d{1,2}\)?-?$/.test(c) || /\.\d{3},/.test(c));
  return clean.map((c) => {
    if (!isAmount(c)) return null;
    const minus = c.includes('-') || c.startsWith('(');
    const digits = c.replace(/[-+()]/g, '');
    const value = Number(
      comma ? digits.replaceAll('.', '').replace(',', '.') : digits.replaceAll(',', ''),
    );
    return Number.isFinite(value) ? (minus ? -value : value) : null;
  });
}

export function readEntries({ rows }: Table, columns: Columns): Entry[] {
  const { text, amount, moneyIn, date, category, by } = columns;
  const read = (i: number | null) => (i === null ? [] : readAmounts(rows.map((r) => r[i] ?? '')));
  const into = read(moneyIn);
  const amounts = read(amount).map((v, i) =>
    moneyIn === null ? v : v === null ? (into[i] ?? null) : -Math.abs(v),
  );
  return rows
    .map((r, i) => ({
      date: date === null ? '' : r[date],
      text: (r[text] ?? '').replace(/\s+/g, ' '),
      amount: amounts[i] ?? null,
      category: (category !== null && (by === null || r[by] === 'you') && r[category]) || null,
    }))
    .filter((e) => e.text);
}

/** A cell as CSV. A text that starts like a formula gets a quote mark, so a spreadsheet leaves it. */
const cell = (v: string) => {
  const safe = /^[=+@-]/.test(v) ? `'${v}` : v;
  return /[",\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
};
export type SortedEntry = Entry & { by: 'you' | 'program' | null };
export function toCsv(entries: readonly SortedEntry[]): string {
  const rows = entries.map((e) =>
    [
      cell(e.date),
      cell(e.text),
      e.amount === null ? '' : String(e.amount),
      cell(e.category ?? ''),
      e.by ?? '',
    ].join(','),
  );
  return [`date,text,amount,category,${BY}`, ...rows].join('\n') + '\n';
}
