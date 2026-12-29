/**
 * Reads a bank statement from a file or from cells copied out of a spreadsheet. Banks agree on
 * nothing: commas, semicolons or tabs; 1,234.56 or 1.234,56; a few lines of address before the
 * table. So this guesses, and the page lets the person correct the guess.
 */
export interface Table {
  /** Names of the columns: from the header if there is one, "Column 1" and so on if not. */
  names: string[];
  rows: string[][];
  /** Rows after the header that do not fit the table, as they came. The page shows them. */
  unread: string[];
}
export interface Columns {
  text: number;
  amount: number | null;
  /** Some banks write money in and money out in two columns. This is the one for money in. */
  moneyIn: number | null;
  /** A column that says which way the money went: Soll and Haben, debit and credit, D and C. */
  way: number | null;
  /** Card statements often write a purchase without a minus. Then every amount changes its sign. */
  flip: boolean;
  date: number | null;
  /** A column this tool wrote before. A bank's own categories are not the person's answers. */
  category: number | null;
  /** Who chose that category. Only the person's own choices are answers. */
  by: number | null;
}
export interface Entry {
  date: string;
  text: string;
  /** Below 0 when the money left. */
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

const DATES = [
  /^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}([ T].*)?$/,
  /^(19|20)\d\d(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$/,
  /^\d{1,2}[ \-/.]+\p{L}{3,10}[ \-/.,]+\d{2,4}$/u,
  /^\p{L}{3,10}\.? \d{1,2},? \d{4}$/u,
];
const isDate = (c: string) => DATES.some((d) => d.test(c));
const CURRENCY =
  /\p{Sc}|(?<!\p{L})(EUR|USD|GBP|CHF|SEK|NOK|DKK|PLN|CZK|HUF|CAD|AUD|NZD|MXN|ARS|CLP|COP|BRL|JPY|INR)(?!\p{L})/giu;
const bare = (c: string) =>
  c
    .replace(CURRENCY, '')
    .replace(/[\s\u00a0\u202f'’]/g, '')
    .replace(/[−–]/, '-');
const AMOUNT_CELL = /^\(?[-+]?\d[\d.,]*-?\)?(CR|DR)?$/i;
const isAmount = (c: string) => !isDate(c) && AMOUNT_CELL.test(bare(c));
/** Empty, or the 0.00 that some banks write in the column they do not use. */
const isNothing = (c: string) => !c || /^[-+]?0*([.,]0*)?$/.test(bare(c));
const letters = (c: string) => (c.match(/\p{L}/gu) ?? []).length;
const share = (rows: string[][], i: number, test: (c: string) => boolean) => {
  const full = rows.map((r) => r[i] ?? '').filter(Boolean);
  return full.length ? full.filter(test).length / full.length : 0;
};

const filledIn = (rows: string[][], i: number) => rows.filter((r) => r[i]).length / rows.length;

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
  const { rows, width } = best;
  const holdsData = (r: string[]) => r.some((c) => isDate(c) || isAmount(c));
  const fits = (r: string[]) => r.length === width && holdsData(r);
  const first = rows.findIndex(fits);
  if (first < 0) return null;
  // The header is the last full row before the data. A broken row may stand between the two.
  const head = rows.slice(0, first).findLastIndex((r) => r.length === width);
  const good: string[][] = [];
  const unread: string[] = [];
  for (const r of rows.slice(head < 0 ? first : head + 1)) {
    // Some exports leave out the last cells of a row when they are empty.
    const full = r.length < width && r.length > 1 ? [...r, ...Array(width - r.length).fill('')] : r;
    if (fits(full)) good.push(full);
    else unread.push(r.filter(Boolean).join('  '));
  }
  return {
    names: Array.from({ length: width }, (_, i) => rows[head]?.[i] || `Column ${i + 1}`),
    rows: good,
    unread,
  };
}

const BY = 'sorted_by';
const MONEY_IN = /credit|cr[ée]dito|abono|haber|haben|gutschrift|ingreso|deposit|paid in|money in/i;
const MONEY_OUT =
  /debit|d[ée]bito|cargo|debe|soll|lastschrift|gasto|pago|withdraw|paid out|money out/i;
const AMOUNT =
  /amount|importe|betrag|umsatz|montant|importo|bedrag|monto|cantidad|valor|value|total/i;
const NOT_AMOUNT = /balance|saldo|solde|\bid\b|\bref|number|n[úu]mero|konto|account|iban/i;
/** The shop's name is best, then what the bank calls the description, then a note. */
const TEXT = [
  /payee|merchant|empf[äa]nger|partner name|counter ?party|beneficiar|^name$/i,
  /descri|concepto|detail|libell|omschrijving|narrative/i,
  /memo|reference|verwendungszweck|buchungstext/i,
];
const CATEGORY = /^(category|categor[ií]a|kategorie|cat[ée]gorie)$/i;
const OUT = /^(s|d|dr|soll|debit|debe|cargo)$/i;
const IN = /^(h|c|cr|haben|credit|haber|abono)$/i;

/** The most likely job of each column. Null if no column holds text. */
export function guessColumns({ names, rows }: Table): Columns | null {
  const all = names.map((_, i) => i);
  const by = names.indexOf(BY) < 0 ? null : names.indexOf(BY);
  const category = all.find((i) => CATEGORY.test(names[i])) ?? null;
  const date = all.find((i) => share(rows, i, isDate) > 0.7) ?? null;
  const way =
    all.find((i) => i !== category && share(rows, i, (c) => OUT.test(c) || IN.test(c)) > 0.95) ??
    null;
  const numbers = all.filter((i) => share(rows, i, isAmount) > 0.7 && share(rows, i, isDate) < 0.7);
  const used = numbers.filter((i) => rows.some((r) => !isNothing(r[i])));

  // By name first. Then a column with cents or a minus, because an order number has neither.
  const looksLikeMoney = (i: number) => rows.some((r) => /[.,]\d{1,2}\D*$|^\D*[-−(]/.test(r[i]));
  const fair = used.filter((i) => !NOT_AMOUNT.test(names[i]));
  let amount =
    fair.find((i) => AMOUNT.test(names[i])) ??
    fair.find(looksLikeMoney) ??
    fair[0] ??
    used.find(looksLikeMoney) ??
    used[0] ??
    null;

  let moneyIn: number | null = null;
  for (const a of used)
    for (const b of used) {
      if (b <= a || moneyIn !== null) continue;
      const filled = rows.map((r) => Number(!isNothing(r[a])) + Number(!isNothing(r[b])));
      if (filled.some((n) => n > 1) || filled.filter((n) => n === 1).length < 0.7 * rows.length)
        continue;
      const swapped = MONEY_IN.test(names[a]) || MONEY_OUT.test(names[b]);
      [amount, moneyIn] = swapped ? [b, a] : [a, b];
    }

  const size = (i: number) => rows.reduce((sum, r) => sum + letters(r[i] ?? ''), 0) / rows.length;
  const texts = all
    .filter((i) => ![category, by, date, way].includes(i) && !numbers.includes(i))
    .filter((i) => share(rows, i, isDate) < 0.7)
    .filter((i) => size(i) >= 2)
    .sort((a, b) => size(b) - size(a));
  const full = texts.filter((i) => filledIn(rows, i) > 0.7);
  const named = TEXT.map((name) => full.find((i) => name.test(names[i])));
  const text = named.find((i) => i !== undefined) ?? texts[0];
  if (text === undefined) return null;
  const guess = {
    text,
    amount,
    moneyIn,
    way,
    date,
    by,
    flip: false,
    category: by === null ? null : category,
  };
  // Most lines of a statement are money that left. This tool's own files already have it right.
  const known = readEntries({ names, rows, unread: [] }, guess).map((e) => e.amount ?? 0);
  const onlyIn = amount !== null && MONEY_IN.test(names[amount]);
  const more = known.filter((v) => v > 0).length > known.filter((v) => v < 0).length;
  return { ...guess, flip: by === null && moneyIn === null && way === null && !onlyIn && more };
}

/** Reads the amounts of one column. All of them together show which mark is the decimal one. */
export function readAmounts(column: readonly string[]): (number | null)[] {
  const clean = column.map(bare);
  const dotted = clean.map((c) => c.replace(/[-+()a-z]/gi, '')).filter((c) => c.includes('.'));
  const comma =
    clean.some((c) => /,\d{1,2}\)?-?(CR|DR)?$/i.test(c) || /\.\d{3},/.test(c)) ||
    // 1.200 next to 2.050 and 35: no bank writes three decimals, so the point marks thousands.
    (dotted.length > 0 && dotted.every((c) => /^\d{1,3}(\.\d{3})+$/.test(c)));
  // Where money in carries "CR", a plain amount is money that left.
  const marked = clean.some((c) => /CR$/i.test(c));
  return clean.map((c) => {
    if (!isAmount(c)) return null;
    const minus = marked ? !/CR$/i.test(c) : /^[(-]|[-)]$|DR$/i.test(c);
    const digits = c.replace(/[-+()a-z]/gi, '');
    const value = Number(
      comma ? digits.replaceAll('.', '').replace(',', '.') : digits.replaceAll(',', ''),
    );
    return Number.isFinite(value) ? (minus && value ? -value : value) : null;
  });
}

export function readEntries({ rows }: Table, columns: Columns): Entry[] {
  const { text, amount, moneyIn, way, date, category, by, flip } = columns;
  const read = (i: number | null) => (i === null ? [] : readAmounts(rows.map((r) => r[i] ?? '')));
  const into = read(moneyIn);
  const amounts = read(amount).map((v, i) => {
    if (moneyIn !== null) return into[i] || (v ? -Math.abs(v) : (v ?? into[i]));
    if (v === null) return null;
    if (way !== null) return OUT.test(rows[i][way]) ? -Math.abs(v) : v;
    return flip && v ? -v : v;
  });
  return rows.map((r, i) => ({
    date: date === null ? '' : r[date],
    text: (r[text] ?? '').replace(/\s+/g, ' ') || '(no description)',
    amount: amounts[i] ?? null,
    category: (category !== null && by !== null && r[by] === 'you' && r[category]) || null,
  }));
}

/**
 * What makes two lines the same shop: every piece that holds a letter, so "PAYPAL *SPOTIFY 4471" is
 * not "PAYPAL *IKEA 9921". Money in and money out are never the same question.
 */
export function shopOf({ text, amount }: Entry): { key: string; pieces: string[] } {
  const pieces = text
    .toLowerCase()
    .split(/\s+/)
    .filter((w) => /\p{L}/u.test(w))
    // Card and reference numbers change; "3b" and "4a" are not worth two questions.
    .map((w) => w.replace(/\d+/g, '#'));
  const kept = pieces.length ? pieces : [text.toLowerCase()];
  return { key: `${kept.join(' ')}${(amount ?? 0) > 0 ? ' (in)' : ''}`, pieces: kept };
}

/** A cell as CSV. A text that starts like a formula gets a quote mark, so a spreadsheet leaves it. */
const cell = (v: string) => {
  const safe = /^[=+@-]/.test(v) ? `'${v}` : v;
  return /[",;\t\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
};
export type SortedEntry = Entry & { by: 'you' | 'program' | null };
/**
 * With a tab as the separator, the rows can be pasted into a spreadsheet. `comma` writes 3,20, for
 * the countries whose spreadsheets read 3.20 as a text or a date.
 */
export function toCsv(entries: readonly SortedEntry[], separator = ',', comma = false): string {
  const rows = entries.map((e) =>
    [
      cell(e.date),
      cell(e.text),
      e.amount === null ? '' : comma ? String(e.amount).replace('.', ',') : String(e.amount),
      cell(e.category ?? ''),
      e.by ?? '',
    ].join(separator),
  );
  return [['date', 'text', 'amount', 'category', BY].join(separator), ...rows].join('\n') + '\n';
}
