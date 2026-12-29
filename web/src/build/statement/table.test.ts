import { describe, expect, it } from 'vitest';
import {
  decode,
  guessColumns,
  parseTable,
  readAmounts,
  readEntries,
  toCsv,
  shopOf,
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
      { date: '', text: 'CAFE LUNA', amount: -3.2 },
      { date: '', text: 'FISH HALL', amount: -12 },
    ]);
  });

  it('joins money in and money out', () => {
    expect(
      read(
        'Date,Details,Paid out,Paid in,Balance\n1/9/2026,CAFE,3.50,,96.50\n2/9/2026,SALARY,,900.00,996.50',
      ),
    ).toMatchObject([{ amount: -3.5 }, { amount: 900 }]);
  });

  it('joins two columns when some rows use neither, or write 0,00 in the other', () => {
    const uk =
      'Date,Details,Paid out,Paid in\n1/9/2026,BALANCE BROUGHT FORWARD,,\n2/9/2026,CAFE,3.50,\n3/9/2026,RENT,700.00,\n4/9/2026,SALARY,,900.00';
    expect(read(uk).map((e) => e.amount)).toEqual([null, -3.5, -700, 900]);
    const es =
      'Fecha;Concepto;Cargo;Abono\n1/9/2026;NOMINA;0,00;1.800,00\n2/9/2026;CAFE;45,20;0,00';
    expect(read(es).map((e) => e.amount)).toEqual([1800, -45.2]);
    const inFirst =
      'Fecha;Concepto;Ingresos;Gastos\n1/9/2026;NOMINA;1.800,00;\n2/9/2026;CAFE;;45,20';
    expect(read(inFirst).map((e) => e.amount)).toEqual([1800, -45.2]);
  });

  it('turns the amounts of a card statement around, where a purchase has no minus', () => {
    const card =
      'Date,Description,Amount\n09/01/2026,WHOLE FOODS,120.00\n09/02/2026,SHELL OIL,60.00\n09/03/2026,CINEMA LUX,20.00\n09/04/2026,AUTOPAY THANK YOU,-200.00';
    expect(read(card).map((e) => e.amount)).toEqual([-120, -60, -20, 200]);
  });

  it('reads which way the money went from its own column', () => {
    const de =
      'Buchungstag;Verwendungszweck;Umsatz;Soll/Haben\n20260901;MIETE;780,00;S\n20260902;GEHALT;2.000,00;H';
    expect(read(de)).toMatchObject([
      { date: '20260901', amount: -780 },
      { date: '20260902', amount: 2000 },
    ]);
    const us =
      'Date,Description,Amount,Type\n9/1/2026,CAFE,3.50,DEBIT\n9/2/2026,PAYROLL,2000.00,CREDIT';
    expect(read(us).map((e) => e.amount)).toEqual([-3.5, 2000]);
  });

  it('is not misled by order numbers, balances and written dates', () => {
    expect(
      read(
        'Transaction ID,Date,Details,Total,Balance\n100234,01 Sep 2026,CAFE LUNA,-3.50,96.50\n100235,02 Sep 2026,RENT,-80.00,16.50',
      ),
    ).toMatchObject([
      { date: '01 Sep 2026', text: 'CAFE LUNA', amount: -3.5 },
      { date: '02 Sep 2026', text: 'RENT', amount: -80 },
    ]);
  });

  it('reads amounts with the currency attached', () => {
    expect(readAmounts(['-34,20EUR', '1.200,00EUR'])).toEqual([-34.2, 1200]);
  });

  it('goes by the name of the column that holds the shop', () => {
    const text = (raw: string) => read(raw).map((e) => e.text);
    expect(
      text(
        'Type,Product,Started Date,Description,Amount,Fee\nCARD_PAYMENT,Current account,2026-09-01 10:00:00,Lidl,-12.10,0.00\nCARD_PAYMENT,Current account,2026-09-02 10:00:00,Bar Koi,-3.10,0.00',
      ),
    ).toEqual(['Lidl', 'Bar Koi']);
    expect(
      text(
        'Buchungsdatum;Zahlungsempfänger*in;Verwendungszweck;Betrag\n01.09.26;LIDL;VISA Debitkartenumsatz vom 31.08.2026;-12,10\n02.09.26;BAR KOI;VISA Debitkartenumsatz vom 01.09.2026;-3,10',
      ),
    ).toEqual(['LIDL', 'BAR KOI']);
  });

  it('does not take the bank’s own categories for answers', () => {
    const card =
      'Date,Description,Category,Amount\n9/1/2026,WHOLE FOODS,Groceries,-20.00\n9/2/2026,CITY CAB,Travel,-8.00';
    expect(read(card).map((e) => e.category)).toEqual([null, null]);
  });

  it('loses no row without saying so', () => {
    const table = parseTable(
      'Date;Description;Amount;Note\n1/9/2026;RENT;-500\n2/9/2026;;-90;x\n3/9/2026;CAFE;-3;y\n4/9/2026;PARIS; TEXAS DINER;-20;z\n5/9/2026;BAR;-4;',
    )!;
    expect(table.unread).toEqual(['4/9/2026  PARIS  TEXAS DINER  -20  z']);
    expect(readEntries(table, guessColumns(table)!)).toMatchObject([
      { text: 'RENT', amount: -500 },
      { text: '(no description)', amount: -90 },
      { text: 'CAFE', amount: -3 },
      { text: 'BAR', amount: -4 },
    ]);
  });

  it('keeps different shops apart', () => {
    const key = (text: string, amount = -1) =>
      shopOf({ date: '', text, amount, category: null }).key;
    expect(key('CARD 4471 CAFE LUNA')).toBe(key('Card 9921 Cafe Luna'));
    expect(key('COMPRA 5540XXXX1234 LIDL')).toBe(key('COMPRA 5540XXXX9876 LIDL'));
    expect(key('PAYPAL *SPOTIFY')).not.toBe(key('PAYPAL *IKEA'));
    expect(key('TRANSFER 20-11-33')).not.toBe(key('TRANSFER J.SMITH'));
    expect(key('TRANSFER 20-11-33', -700)).not.toBe(key('TRANSFER 20-11-33', 900));
  });

  it('finds the decimal mark from the whole column', () => {
    expect(readAmounts(['1.234', '-5,20'])).toEqual([1234, -5.2]);
    expect(readAmounts(['1,234', '-5.20'])).toEqual([1234, -5.2]);
    expect(readAmounts(['1.234,00', '12'])).toEqual([1234, 12]);
    expect(readAmounts(['-1.200', '1.800', '35'])).toEqual([-1200, 1800, 35]);
    expect(readAmounts(['CHF -12.50', '900.00 CR', '3.50'])).toEqual([-12.5, 900, -3.5]);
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
    expect(read(toCsv(entries, '\t'))).toEqual(plain);
    expect(read(toCsv(entries, ';', true))).toEqual(plain);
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
