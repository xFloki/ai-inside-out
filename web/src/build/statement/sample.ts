/**
 * Three months of a bank statement that nobody owns. The shops do not exist and the lines are
 * made up, but they are written the way banks write them: card numbers, towns and capitals
 * around the one word that matters. The seed is fixed, so every visitor gets the same lines.
 */
import { createRng } from '@core/rng';

export interface Line {
  date: string;
  text: string;
  amount: number;
  /** What a person would answer. The sorter only sees it when it asks. */
  category: string;
}

type Shop = [category: string, times: number, low: number, high: number, texts: string[]];

const SHOPS: Shop[] = [
  ['Groceries', 11, 18, 74, ['FRESCO MARKET {n} RIVERTON', 'FRESCO MARKET {n} EASTGATE']],
  ['Groceries', 7, 9, 38, ['GREEN BASKET FOODS {n}', 'GREEN BASKET ONLINE {n}']],
  ['Groceries', 8, 2, 7, ['CORNER BAKERY RIVERTON']],
  ['Groceries', 3, 12, 30, ['FISH AND FRUIT MARKET HALL']],
  ['Eating out', 9, 3, 9, ['CAFE LUNA RIVERTON', 'CAFE CENTRAL RIVERTON']],
  ['Eating out', 5, 14, 32, ['LUNA PIZZERIA {n}', 'PIZZERIA VESUVIO EASTGATE']],
  ['Eating out', 4, 11, 24, ['NOODLE BAR KOI', 'BAR THE LAST GOOSE']],
  ['Eating out', 3, 12, 27, ['BURGER GARAGE {n}']],
  ['Transport', 8, 10, 20, ['METRO TOP UP {n}', 'METRO TOP UP CENTRAL {n}']],
  ['Transport', 4, 9, 46, ['NORTH RAIL TICKETS {n}']],
  ['Transport', 5, 3, 14, ['PARKING CENTRAL {n}', 'PARKING EASTGATE {n}']],
  ['Transport', 4, 35, 62, ['FUEL STOP A7 {n}']],
  ['Home', 3, 780, 780, ['RENT FLAT 3B']],
  ['Home', 3, 41, 88, ['BRIGHT ENERGY BILL {n}']],
  ['Home', 3, 32, 32, ['FIBERNET INTERNET BILL {n}']],
  ['Home', 2, 19, 26, ['CLEAR WATER BILL {n}']],
  ['Home', 3, 8, 54, ['TOOLBOX HARDWARE EASTGATE']],
  ['Fun', 3, 12, 12, ['STREAMBOX SUBSCRIPTION {n}']],
  ['Fun', 3, 8, 18, ['CINEMA LUX CENTRAL']],
  ['Fun', 4, 5, 59, ['PIXEL GAMES STORE {n}']],
  ['Fun', 3, 9, 28, ['BOOK NOOK RIVERTON']],
  ['Fun', 2, 6, 16, ['LUNA PARK ARCADE']],
  ['Health', 5, 4, 23, ['PHARMACY PLAZA {n}', 'PHARMACY NORTH {n}']],
  ['Health', 3, 29, 29, ['IRON GYM SUBSCRIPTION {n}']],
  ['Health', 2, 45, 90, ['DENTIST DR OKORO RIVERTON']],
];
const DAYS = 90;

const PREFIX: Record<string, string> = { Home: 'DIRECT DEBIT ' };

/** Another seed gives another statement of the same person, for the tests. */
export function makeSample(seed: number): Line[] {
  const random = createRng(seed);
  const between = (low: number, high: number) => low + (high - low) * random();
  const lines = SHOPS.flatMap(([category, times, low, high, texts]) =>
    Array.from({ length: times }, (_, i) => {
      const day = Math.floor(((i + random()) / times) * DAYS);
      const text = texts[Math.floor(random() * texts.length)];
      return {
        day,
        category,
        text: `${PREFIX[category] ?? 'CARD PAYMENT '}${text}`.replace('{n}', () =>
          String(Math.floor(between(1000, 9999))),
        ),
        amount: -(low === high ? low : Math.round(between(low, high) * 100) / 100),
      };
    }),
  );
  lines.sort((a, b) => a.day - b.day || (a.text < b.text ? -1 : 1));
  return lines.map(({ day, ...line }) => ({
    ...line,
    date: new Date(Date.UTC(2026, 8, 1 + day)).toISOString().slice(0, 10),
  }));
}

export const SAMPLE: readonly Line[] = makeSample(7);
export const CATEGORIES = [...new Set(SHOPS.map(([category]) => category))];
