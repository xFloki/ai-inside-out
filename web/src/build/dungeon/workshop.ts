/**
 * The workshop: it makes many maps, throws away those without a way out, lets simulated players
 * lose in the others, and keeps the one closest to the difficulty you asked for.
 */
import { Game, KINDS, furnish, type Dungeon, type Move } from './game.ts';
import { STEPS, dice, distances, type Dice, type Floor } from './map.ts';

/** Share of simulated players that should lose. */
export const LEVELS = [
  { id: 'easy', name: 'Easy', lose: 0.1, monsters: [2, 6] },
  { id: 'fair', name: 'Fair', lose: 0.35, monsters: [5, 11] },
  { id: 'hard', name: 'Hard', lose: 0.7, monsters: [9, 17] },
] as const;
export type Level = (typeof LEVELS)[number];

export const PLAYERS = 40;
/** Maps with a way out that are measured before one is chosen. */
export const BENCH = 12;
/** A player that has not found the way out by then has lost its nerve. */
const PATIENCE = 200;

/**
 * A simulated player. It walks to the way out by the shortest way, hits what stands next to it,
 * goes for the potion when it is hurt, and one turn in eight it does something silly.
 */
export function decide(game: Game, toExit: Int16Array, next: Dice): Move {
  const { you, dungeon, monsters, things, hearts } = game;
  if (next() < 1 / 8) return Math.floor(next() * 4) as Move;
  const beside = monsters
    .filter((m) => STEPS.includes((m.cell - you) as (typeof STEPS)[number]))
    .sort((a, b) => a.hits - b.hits || KINDS[b.kind].bite - KINDS[a.kind].bite)[0];
  if (beside) return STEPS.indexOf((beside.cell - you) as (typeof STEPS)[number]) as Move;
  let far = toExit;
  if (hearts <= 2) {
    const potion = [...things].find(([, t]) => t === 'potion');
    if (potion) far = distances(dungeon.floor, potion[0]);
  }
  const step = STEPS.findIndex((s) => dungeon.floor[you + s] && far[you + s] === far[you] - 1);
  return (step < 0 ? 4 : step) as Move;
}

/** The share of simulated players that lose in this dungeon. */
export function difficulty(dungeon: Dungeon, seed: number, players = PLAYERS): number {
  const toExit = distances(dungeon.floor, dungeon.exit);
  let lost = 0;
  for (let p = 0; p < players; p++) {
    const game = new Game(dungeon, seed + p);
    const next = dice(seed * 77 + p);
    while (!game.over && game.turn < PATIENCE) game.play(decide(game, toExit, next));
    if (game.over !== 'out') lost++;
  }
  return lost / players;
}

export interface Trial {
  seed: number;
  floor: Floor;
  /** Null: thrown away, because nobody could get out. */
  dungeon: Dungeon | null;
  lose: number;
}

/** Makes and measures one map after another, until twelve could be played. */
export function* trials(
  make: (seed: number) => Floor,
  level: Level,
  seed: number,
  most = 60,
): Generator<Trial> {
  const [low, high] = level.monsters;
  for (let k = 0, good = 0; k < most && good < BENCH; k++) {
    const own = seed * 1000 + k;
    const floor = make(own);
    // The twelve get more and more monsters, so that some are too easy and some too hard.
    const count = Math.round(low + ((high - low) * good) / (BENCH - 1));
    const dungeon = furnish(floor, count, own);
    if (dungeon) good++;
    yield { seed: own, floor, dungeon, lose: dungeon ? difficulty(dungeon, own) : 1 };
  }
}

/** The position in the list of the map closest to what was asked for, or -1. */
export function pick(list: readonly Trial[], level: Level): number {
  let best = -1;
  list.forEach((t, i) => {
    if (!t.dungeon) return;
    if (best < 0 || Math.abs(t.lose - level.lose) < Math.abs(list[best].lose - level.lose))
      best = i;
  });
  return best;
}
