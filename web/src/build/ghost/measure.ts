/**
 * The numbers the exercise quotes: 60 simulated drivers go through the whole story.
 *
 *   node web/src/build/ghost/measure.ts     # from the repository root; writes measured.json
 *
 * ghost.test.ts runs it again and compares.
 */
import { FLOCKS } from './game.ts';
import { coached, drive, lapOf } from './drivers.ts';
import {
  accuracy,
  pairOf,
  pairWithLast,
  press,
  remembering,
  shuffled,
  train,
  type Weights,
} from './learner.ts';
import type { Key } from './track.ts';

export function measure(people = 60) {
  const share = (list: boolean[]) => Math.round((100 * list.filter(Boolean).length) / list.length);
  const mean = (list: number[]) =>
    Math.round((1000 * list.reduce((a, b) => a + b, 0)) / list.length) / 10;
  const plain = (w: Weights) => (view: number[]) => press(view, w);
  const withLast = (w: Weights) => (view: number[], last: Key) => press(remembering(view, last), w);
  const finishes = (ghost: (view: number[], last: Key) => Key, flock: keyof typeof FLOCKS) =>
    drive(FLOCKS[flock], (run, view) => ghost(view, run.last)).run.ended;

  const got = {
    empty: [] as boolean[],
    sheep: [] as boolean[],
    firstSheep: [] as boolean[],
    coachedOnce: [] as boolean[],
    coachedTwice: [] as boolean[],
    moved: [] as boolean[],
    empty2: [] as boolean[],
    moreLaps: [] as boolean[],
    onlySheep: [] as boolean[],
    lastSheep: [] as boolean[],
    lastEmpty: [] as boolean[],
    lastMoved: [] as boolean[],
  };
  const scores = {
    plain: [] as number[],
    last: [] as number[],
    plainNew: [] as number[],
    lastNew: [] as number[],
  };
  const sizes = { lap: [] as number[], corrections: [] as number[] };
  /** How often a key is the same as the one before it. */
  const repeats = { people: [] as number[], plain: [] as number[], last: [] as number[] };
  const repeated = (moments: { key: Key; last: Key }[]) =>
    moments.filter((m) => m.key === m.last).length / moments.length;
  let zero = true;
  let drivers = 0;
  for (let who = 0; who < people; who++) {
    const lap = lapOf(who, who);
    const fresh = lapOf(who, who + 500, FLOCKS.moved);
    if (lap.run.ended !== 'lap' || fresh.run.ended !== 'lap') continue;
    drivers += 1;
    const one = train(shuffled(lap.moments.map(pairOf)));
    zero &&= one.every((row) => row.slice(5, 9).every((w) => w === 0));
    got.empty.push(finishes(plain(one), 'none') === 'lap');
    const met = drive(FLOCKS.first, (_, view) => press(view, one)).run;
    got.sheep.push(met.ended === 'lap');
    got.firstSheep.push(met.ended === 'sheep' && met.bumped === FLOCKS.first[0]);
    const more = [1, 2, 3].flatMap((k) => lapOf(who, who + 100 * k).moments);
    got.moreLaps.push(
      finishes(plain(train(shuffled([...lap.moments, ...more].map(pairOf)))), 'first') === 'lap',
    );

    const fix1 = coached(who, who + 7, FLOCKS.first, plain(one)).moments;
    const all1 = [...lap.moments, ...fix1];
    const two = train(shuffled(all1.map(pairOf)));
    got.coachedOnce.push(finishes(plain(two), 'first') === 'lap');
    got.moved.push(finishes(plain(two), 'moved') === 'lap');
    got.empty2.push(finishes(plain(two), 'none') === 'lap');
    got.onlySheep.push(finishes(plain(train(shuffled(fix1.map(pairOf)))), 'first') === 'lap');
    const fix2 = coached(who, who + 14, FLOCKS.first, plain(two)).moments;
    got.coachedTwice.push(
      finishes(plain(train(shuffled([...all1, ...fix2].map(pairOf)))), 'first') === 'lap',
    );

    const memory = train(shuffled(all1.map(pairWithLast)));
    got.lastSheep.push(finishes(withLast(memory), 'first') === 'lap');
    got.lastMoved.push(finishes(withLast(memory), 'moved') === 'lap');
    got.lastEmpty.push(finishes(withLast(memory), 'none') === 'lap');
    scores.plain.push(accuracy(all1.map(pairOf), two));
    scores.last.push(accuracy(all1.map(pairWithLast), memory));
    scores.plainNew.push(accuracy(fresh.moments.map(pairOf), two));
    scores.lastNew.push(accuracy(fresh.moments.map(pairWithLast), memory));
    repeats.people.push(repeated(all1));
    repeats.plain.push(repeated(drive(FLOCKS.first, (_, view) => press(view, two)).moments));
    repeats.last.push(
      repeated(drive(FLOCKS.first, (run, view) => withLast(memory)(view, run.last)).moments),
    );
    sizes.lap.push(lap.moments.length);
    sizes.corrections.push(fix1.length);
  }
  return {
    people,
    /** Those who finish a lap themselves, with and without sheep. The rest are left out. */
    drivers,
    /** Percent of the drivers whose ghost finishes a lap. */
    finishes: Object.fromEntries(Object.entries(got).map(([k, v]) => [k, share(v)])) as Record<
      keyof typeof got,
      number
    >,
    /** Percent of moments in which the ghost picks the driver's key. `…New`: a lap it never saw. */
    accuracy: Object.fromEntries(Object.entries(scores).map(([k, v]) => [k, mean(v)])) as Record<
      keyof typeof scores,
      number
    >,
    /** Percent of keys that repeat the one before. */
    repeats: Object.fromEntries(
      Object.entries(repeats).map(([k, v]) => [k, Math.round(mean(v))]),
    ) as Record<keyof typeof repeats, number>,
    moments: {
      lap: Math.round(mean(sizes.lap) / 100),
      corrections: Math.round(mean(sizes.corrections) / 100),
    },
    sheepWeightsStayZero: zero,
  };
}

if (process.argv[1]?.endsWith('ghost/measure.ts')) {
  const { writeFileSync } = await import('node:fs');
  writeFileSync(
    new URL('./measured.json', import.meta.url),
    `${JSON.stringify(measure(), null, 2)}\n`,
  );
}
