/**
 * The numbers the exercise quotes: 60 made-up hands go through the whole story. It also trains the
 * network you play with in step 1.
 *
 *   node web/src/build/runes/measure.ts     # from the repository root; about half a minute
 *
 * It writes measured.json and ready.json. runes.test.ts measures again and compares.
 */
import {
  HIDDEN,
  MORE,
  PASSES,
  fresh,
  learn,
  look,
  random,
  share,
  shuffled,
  surprise,
  train,
  trainVaried,
  type Net,
} from './network.ts';
import { hand, hurried, moved, pixels, practice, type Example, type Rune } from './rune.ts';

const mean = (list: number[]) => list.reduce((a, b) => a + b, 0) / list.length;
const percent = (list: number[]) => Math.round(100 * mean(list));

/** Learning with `blame` stuck at 0: only the last layer moves. */
function lastLayerOnly(net: Net, drawings: readonly Example[], passes: number): Net {
  const seen = drawings.map(([d, rune]) => [pixels(d), rune] as const);
  for (let p = 0; p < passes; p++)
    for (const [picture, rune] of seen) net = [net[0], learn(net, picture, rune)[1]];
  return net;
}
const loss = (net: Net, examples: readonly Example[]) =>
  mean(examples.map(([d, rune]) => surprise(look(net, pixels(d))[1], rune)));

export function measure(people = 60) {
  const got: Record<string, number[]> = {};
  const note = (name: string, value: number) => (got[name] ??= []).push(value);
  for (let p = 1; p <= people; p++) {
    const own = shuffled(practice(p));
    const careful = practice(p, 30).slice(20);
    const wild = hurried(p, 100);
    const others = hurried(p + 500, 100);
    const plain = train(fresh(), own, PASSES);
    const varied = trainVaried(fresh(), own, MORE, random(p));
    note('plainOwn', share(plain, own));
    note('plainCareful', share(plain, careful));
    note('plainWild', share(plain, wild));
    note('plainOthers', share(plain, others));
    note('variedOwn', share(varied, own));
    note('variedCareful', share(varied, careful));
    note('variedWild', share(varied, wild));
    note('variedOthers', share(varied, others));
    note('longerWild', share(train(plain, own, MORE - PASSES), wild));
    note('moreDrawingsWild', share(train(fresh(), shuffled(practice(p, 15)), PASSES), wild));
    const last = lastLayerOnly(fresh(), own, PASSES);
    note('lastOnlyWild', share(last, wild));
    note('lastOnlyOwn', share(last, own));
    note('blankWild', share(fresh(), wild));
    note('surpriseOwn', loss(plain, own));
    note('surpriseWild', loss(plain, wild));
    note('surpriseVariedWild', loss(varied, wild));
  }
  const out: Record<string, number> = { people, weights: HIDDEN * 145 + 4 * (HIDDEN + 1) };
  for (const [name, list] of Object.entries(got))
    out[name] = name.startsWith('surprise') ? Math.round(100 * mean(list)) / 100 : percent(list);
  return out;
}

/** Step 1 needs a network that reads most people: it learns from 400 other hands. */
export function makeReady(drawings = 60_000): Net {
  const hands = Array.from({ length: 400 }, (_, i) => hand(20_000 + i));
  const next = random(99);
  let net = fresh(5);
  for (let i = 0; i < drawings; i++) {
    const rune = Math.floor(next() * 4) as Rune;
    const size = 0.4 + next() * 0.65;
    const room = Math.max(0.05, 0.9 - 0.8 * size);
    const at = () => (next() * 2 - 1) * room;
    const d = moved(hands[Math.floor(next() * 400)](rune, next, 1.6), size, at(), at());
    net = learn(net, pixels(d), rune);
  }
  return net.map((layer) => layer.map((row) => row.map((w) => Math.round(w * 1000) / 1000))) as Net;
}

if (typeof process !== 'undefined' && process.argv[1]?.endsWith('runes/measure.ts')) {
  const { writeFileSync } = await import('node:fs');
  const here = (name: string) => new URL(name, import.meta.url);
  const ready = makeReady();
  writeFileSync(here('ready.json'), `${JSON.stringify(ready)}\n`);
  const reads = Math.round(
    (1000 * mean(Array.from({ length: 60 }, (_, i) => share(ready, hurried(i + 501, 100))))) / 10,
  );
  const all = { ...measure(), ready: reads };
  writeFileSync(here('measured.json'), `${JSON.stringify(all, null, 2)}\n`);
  console.log(all);
}
