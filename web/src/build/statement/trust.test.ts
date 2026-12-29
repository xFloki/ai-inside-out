// The rule for deciding alone, played out as the tool does it: one question per shop.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { expect, it } from 'vitest';
import type { DrawResult } from '../python/python';
import { createRng } from '@core/rng';
import { makeSample } from './sample';
import { GIVEN, statement } from './statement';
import { shopOf } from './table';
import { evidence } from './trust';

interface Shop {
  text: string;
  words: string[];
  category: string;
  times: number;
}

it('does not back a guess about a name it has never seen', () => {
  const told = [
    { words: ['card', 'cafe'], category: 'Eating out' },
    { words: ['card', 'pharmacy'], category: 'Health' },
    { words: ['direct', 'debit', 'sepa', 'energy'], category: 'Home' },
  ];
  const netflix = ['direct', 'debit', 'sepa', 'netflix'];
  const shops = [...told.map((t) => t.words), netflix, ['card', 'pharmacy', 'plaza'], ['card']];
  const proof = evidence(told, shops);
  // Three of its four words are known under Home, and none of them is the name.
  expect(proof.backs(netflix, 'Home')).toBe(false);
  expect(proof.backs(['card'], 'Health')).toBe(false);
  expect(proof.backs(['card', 'pharmacy', 'plaza'], 'Health')).toBe(false);
  expect(proof.backs(['card', 'pharmacy'], 'Health')).toBe(true);
  expect(evidence(told.slice(0, 2), shops).backs(['card', 'pharmacy'], 'Health')).toBe(false);
});

/** Statements whose lines end in a town, which many shops share. The hard case for a guess. */
function withTowns(seed: number) {
  const rng = createRng(seed);
  const shops: Record<string, string> = {
    'GREEN BASKET': 'Groceries',
    'FRESCO MARKET': 'Groceries',
    'CORNER BAKERY': 'Groceries',
    'BAR MANOLO': 'Eating out',
    'PIZZERIA VESUVIO': 'Eating out',
    'CAFE LUNA': 'Eating out',
    'NORTH RAIL': 'Transport',
    'CITY CAB': 'Transport',
    FUELSTOP: 'Transport',
    TOOLBOX: 'Home',
    'BRIGHT ENERGY': 'Home',
    'CINEMA LUX': 'Fun',
    'BOOK CELLAR': 'Fun',
    'PHARMACY RUIZ': 'Health',
    'DENTAL PLAZA': 'Health',
  };
  const towns = ['MADRID', 'MADRID', 'MADRID', 'GETAFE', 'GETAFE', 'TOLEDO'];
  return Object.entries(shops).flatMap(([shop, category]) =>
    Array.from({ length: 1 + Math.floor(rng() * 6) }, () => ({
      text: `CARD ${1000 + Math.floor(rng() * 9000)} ${shop} ${towns[Math.floor(rng() * 6)]}`,
      category,
    })),
  );
}

/** A short Spanish statement, where the bank's own words are longer than the shop's name. */
function withBankWords(seed: number) {
  const rng = createRng(seed);
  const shops: Record<string, string> = {
    MERCADONA: 'Groceries',
    LIDL: 'Groceries',
    'PANADERIA LOPEZ': 'Groceries',
    'BAR MANOLO': 'Eating out',
    TELEPIZZA: 'Eating out',
    REPSOL: 'Transport',
    RENFE: 'Transport',
    'FARMACIA SOL': 'Health',
    'CINES YELMO': 'Fun',
    IKEA: 'Home',
  };
  const bills: Record<string, string> = {
    'RECIBO DOMICILIADO SEPA IBERDROLA CLIENTES': 'Home',
    'RECIBO DOMICILIADO SEPA NETFLIX': 'Fun',
    'RECIBO DOMICILIADO SEPA GIMNASIO METROPOLITAN': 'Health',
    'TRANSFERENCIA A FAVOR DE MARIA PEREZ ALQUILER': 'Home',
    'TRANSFERENCIA A FAVOR DE JUAN LOPEZ': 'Fun',
    'BIZUM ENVIADO A ANA': 'Fun',
    'BIZUM ENVIADO A LUIS GARCIA': 'Eating out',
  };
  const cards = Object.entries(shops).flatMap(([shop, category]) =>
    Array.from({ length: Math.floor(rng() * 5) }, () => ({
      text: `COMPRA TARJ. 5540XXXXXXXX${1000 + Math.floor(rng() * 9000)} ${shop} MADRID`,
      category,
    })),
  );
  const all = [...cards, ...Object.entries(bills).map(([text, category]) => ({ text, category }))];
  return all
    .map((l) => ({ l, at: rng() }))
    .sort((a, b) => a.at - b.at)
    .map(({ l }) => l);
}

it.each([
  ['the usual made-up statements', makeSample, 0.95],
  ['lines that end in a town', withTowns, 1],
  ['lines with more bank than shop', withBankWords, 1],
])(
  'never decides wrongly on %s',
  async (_, make, most) => {
    const python = await loadPyodide();
    const harness = fileURLToPath(new URL('../python/harness.py', import.meta.url));
    python.runPython(fs.readFileSync(harness, 'utf8'));
    const call = (name: string, r: unknown) =>
      JSON.parse(python.globals.get(name)(JSON.stringify(r)));
    const draw = (ask: unknown): DrawResult => call('draw', { ask });
    call('run', { given: GIVEN, pieces: statement.steps.map((s) => [s.id, s.solution]) });

    let lines = 0;
    let wrong = 0;
    let shopsInAll = 0;
    let questions = 0;
    let worst = 0;
    // Seeds 1 to 30 were used to choose the rule. These were not.
    for (let seed = 101; seed <= 112; seed++) {
      const shops = new Map<string, Shop>();
      const sample = make(seed);
      sample.forEach((l) => {
        const { key, pieces } = shopOf({ date: '', amount: -1, category: null, text: l.text });
        const shop = shops.get(key) ?? { ...l, words: pieces, times: 0 };
        shops.set(key, { ...shop, times: shop.times + 1 });
      });
      let open = [...shops.values()].sort((a, b) => b.times - a.times);
      const rest = new Set(open);
      const answered: Shop[] = [];
      let pick = open[0];
      for (;;) {
        rest.delete(pick);
        answered.push(pick);
        const examples = answered.flatMap((s) => Array(s.times).fill([s.text, s.category]));
        const left = [...rest];
        const texts = left.map((s) => s.text);
        const guesses = draw({ s: ['sort_all', [[examples, texts]]] }).s[0] as [string, number][];
        const proof = evidence(
          answered,
          [...shops.values()].map((s) => s.words),
        );
        const alone = left.filter(
          (s, i) => guesses[i][1] >= 0.5 && proof.backs(s.words, guesses[i][0]),
        );
        const bad = alone
          .filter((s) => guesses[left.indexOf(s)][0] !== s.category)
          .reduce((n, s) => n + s.times, 0);
        worst = Math.max(worst, bad);
        open = left.filter((s) => !alone.includes(s));
        if (!open.length) {
          wrong += bad;
          break;
        }
        const next = draw({ q: ['ask_next', [[examples, open.map((s) => s.text)]]] }).q[0];
        pick = open.find((s) => s.text === next)!;
      }
      lines += sample.length;
      questions += answered.length;
      shopsInAll += shops.size;
    }
    console.info({ lines, wrong, shopsInAll, questions, worst });
    // `worst` counts what is on screen on the way, not only at the end.
    expect({ wrong, worst }).toEqual({ wrong: 0, worst: 0 });
    expect(questions).toBeLessThanOrEqual(most * shopsInAll);
  },
  120_000,
);
