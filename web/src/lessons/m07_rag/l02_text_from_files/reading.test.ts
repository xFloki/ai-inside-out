import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  findCompounds,
  findQuote,
  joinHyphen,
  quoteWords,
  read,
  segments,
  toWords,
  type PagesFile,
  type Repairs,
} from './reading';

const dir = new URL('../../../../public/data/m07_rag/l02_text_from_files/', import.meta.url);
const file = unwrapData<PagesFile>(
  JSON.parse(readFileSync(new URL('pages.json', dir), 'utf8')),
).data;
const page = (id: string) => file.pages.find((p) => p.id === id)!;
const run = (id: string, repairs: Partial<Repairs>) =>
  read(toWords(page(id).words), {
    order: 'across',
    furniture: false,
    join: false,
    headings: false,
    ...repairs,
  });
const texts = (id: string, repairs: Partial<Repairs>) => run(id, repairs).map((b) => b.text);

describe('the port agrees with repair.py', () => {
  it.each(['columns', 'table'])('on the page "%s"', (id) => {
    const { expected } = page(id);
    expect(texts(id, {})).toEqual(expected.across);
    expect(texts(id, { order: 'columns', furniture: true })).toEqual(expected.columns);
    expect(texts(id, { order: 'columns', furniture: true, join: true })).toEqual(expected.joined);
  });
  it('on the table read by rows', () => {
    const rows = texts('table', { order: 'rows', furniture: true, headings: true });
    const [heading, table] = page('table').expected.table!;
    expect(rows[0]).toBe(heading);
    expect(rows.slice(1)).toEqual(table.split('\n').filter((line) => !line.includes('---')));
  });
});

describe('findQuote', () => {
  const whole = (repairs: Partial<Repairs>) =>
    file.questions.filter((q) => findQuote(run('columns', repairs), q.evidence)).length;
  it('finds no answer when the page is read across, and all four after the repairs', () => {
    expect(whole({})).toBe(0);
    expect(whole({ order: 'columns', furniture: true, join: true, headings: true })).toBe(4);
  });
  it('returns the quote split over the lines that hold it', () => {
    const blocks = run('columns', { order: 'columns' });
    const quote = file.questions.find((q) => q.id === 'q28')!.evidence;
    const parts = [...findQuote(blocks, quote)!].map(([i, [a, b]]) => blocks[i].text.slice(a, b));
    expect(parts.length).toBeGreaterThan(1);
    expect(parts.join(' ')).toBe(quote);
  });
});

describe('quoteWords and segments', () => {
  const words = toWords(page('columns').words);
  it('mark the whole quote and nothing else in the repaired text', () => {
    const blocks = read(words, { order: 'columns', furniture: true, join: true, headings: true });
    for (const { evidence } of file.questions) {
      const marked = quoteWords(words, evidence);
      const on = blocks.flatMap((b) => segments(b, marked)).filter((s) => s.on);
      expect(on).toHaveLength(1);
      // Words keep their punctuation, so at most one mark is extra.
      expect(on[0].text.replace(/[.,:]$/, '')).toBe(evidence);
    }
  });
  it('never change the text', () => {
    const marked = quoteWords(words, file.questions[0].evidence);
    for (const block of read(words, {
      order: 'across',
      furniture: false,
      join: false,
      headings: true,
    })) {
      expect(
        segments(block, marked)
          .map((s) => s.text)
          .join(''),
      ).toBe(block.text);
    }
  });
});

describe('joinHyphen', () => {
  it('drops the hyphen of the printer and keeps the one of the word', () => {
    const compounds = findCompounds(toWords(page('columns').words));
    expect(joinHyphen('mostly from sun-', 'light, and', compounds)).toBe(
      'mostly from sunlight, and',
    );
    expect(joinHyphen('stores 120 kilowatt-', 'hours, enough', compounds)).toBe(
      'stores 120 kilowatt-hours, enough',
    );
  });
});
