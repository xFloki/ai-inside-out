import { describe, expect, it } from 'vitest';
import {
  decode,
  guessColumns,
  parseTable,
  readAmounts,
  readEntries,
  toCsv,
  type SortedEntry,
} from './table';

const read = (raw: string) => {
  const table = parseTable(raw)!;
  return readEntries(table, guessColumns(table)!);
};

describe('reading a statement', () => {
  it('reads a plain CSV', () => {
    expect(
      read(
        'Date,Description,Amount,Balance\n2026-09-01,"CAFE, LUNA",-7.98,1200.10\n2026-09-02,RENT,-780,420.10\n',
      ),
    ).toEqual([
      { date: '2026-09-01', text: 'CAFE, LUNA', amount: -7.98, category: null },
      { date: '2026-09-02', text: 'RENT', amount: -780, category: null },
    ]);
  });

  it('reads a Spanish export with an address on top, semicolons and decimal commas', () => {
    const raw =
      'Banco Inventado S.A.\r\nCuenta;ES00 0000\r\n\r\nFecha;Fecha valor;Concepto;Importe;Saldo\r\n' +
      '01/09/2026;02/09/2026;COMPRA TARJ. 5540 PANADERÍA LA ESQUINA;-1.234,50 €;3.000,00 €\r\n' +
      '03/09/2026;03/09/2026;NÓMINA SEPTIEMBRE;1.800,00 €;4.800,00 €\r\n';
    expect(read(raw)).toEqual([
      {
        date: '01/09/2026',
        text: 'COMPRA TARJ. 5540 PANADERÍA LA ESQUINA',
        amount: -1234.5,
        category: null,
      },
      { date: '03/09/2026', text: 'NÓMINA SEPTIEMBRE', amount: 1800, category: null },
    ]);
  });

  it('reads cells copied from a spreadsheet, with no header', () => {
    expect(read('1/9/2026\tMETRO TOP UP\t-10\n2/9/2026\tCAFE\t-3.5')).toMatchObject([
      { text: 'METRO TOP UP', amount: -10 },
      { text: 'CAFE', amount: -3.5 },
    ]);
  });

  it('manages without dates or amounts, and gives up on plain text', () => {
    expect(parseTable('hello\nworld')).toBeNull();
    expect(read('Shop,Paid\nCAFE LUNA,3.20\nFISH HALL,12.00')).toMatchObject([
      { date: '', text: 'CAFE LUNA', amount: 3.2 },
      { date: '', text: 'FISH HALL', amount: 12 },
    ]);
  });

  it('joins money in and money out', () => {
    expect(
      read(
        'Date,Details,Paid out,Paid in,Balance\n1/9/2026,CAFE,3.50,,96.50\n2/9/2026,SALARY,,900.00,996.50',
      ),
    ).toMatchObject([{ amount: -3.5 }, { amount: 900 }]);
  });

  it('finds the decimal mark from the whole column', () => {
    expect(readAmounts(['1.234', '-5,20'])).toEqual([1234, -5.2]);
    expect(readAmounts(['1,234', '-5.20'])).toEqual([1234, -5.2]);
    expect(readAmounts(['1.234,00', '12'])).toEqual([1234, 12]);
    expect(readAmounts(['(3.10)', '4.00-', '−2.5', 'n/a'])).toEqual([-3.1, -4, -2.5, null]);
  });

  it('reads its own file again, and takes only your own choices as answers', () => {
    const entries: SortedEntry[] = [
      {
        date: '2026-09-01',
        text: 'BAR "KOI", RIVERTON',
        amount: -11.2,
        category: 'Eating out',
        by: 'you',
      },
      { date: '2026-09-02', text: 'UNKNOWN', amount: null, category: null, by: null },
      { date: '2026-09-03', text: 'CAFE', amount: -2, category: 'Eating out', by: 'program' },
    ];
    const plain = entries.map(({ by, ...e }) => (by === 'you' ? e : { ...e, category: null }));
    expect(read(toCsv(entries))).toEqual(plain);
  });

  it('writes no text a spreadsheet would run as a formula', () => {
    expect(toCsv([{ date: '', text: '=1+1', amount: 1, category: null, by: null }])).toContain(
      "'=1+1",
    );
  });

  it('reads the old Windows encoding', () => {
    expect(decode(new Uint8Array([0x4e, 0xd3, 0x4d, 0x49, 0x4e, 0x41]).buffer)).toBe('NÓMINA');
    expect(decode(new TextEncoder().encode('NÓMINA').buffer as ArrayBuffer)).toBe('NÓMINA');
  });
});
