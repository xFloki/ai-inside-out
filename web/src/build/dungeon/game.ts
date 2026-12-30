/**
 * The rules of the game, one turn at a time: you act, and then every monster does. You and the
 * simulated players use this same code. No clock and no drawing.
 */
import { COLS, STEPS, dice, distances, doors, type Dice, type Floor } from './map.ts';

export const HEARTS = 5;
export type Kind = 'slime' | 'bat' | 'ogre';
export interface KindRules {
  name: string;
  hits: number;
  /** Hearts it takes from you. */
  bite: number;
  /** It acts every so many turns. */
  pace: number;
  /** It notices you from this many steps away. */
  nose: number;
  /** How often it moves in a random direction instead of toward you. */
  drunk: number;
  about: string;
}
export const KINDS: Record<Kind, KindRules> = {
  slime: {
    name: 'Slime',
    hits: 1,
    bite: 1,
    pace: 2,
    nose: 7,
    drunk: 0,
    about: 'One hit. Moves every second turn.',
  },
  bat: {
    name: 'Bat',
    hits: 1,
    bite: 1,
    pace: 1,
    nose: 8,
    drunk: 0.5,
    about: 'One hit. Fast, and flies where it likes half of the time.',
  },
  ogre: {
    name: 'Ogre',
    hits: 3,
    bite: 2,
    pace: 2,
    nose: 6,
    drunk: 0,
    about: 'Three hits, and it takes two hearts at a time. Best avoided.',
  },
};

export interface Monster {
  id: number;
  kind: Kind;
  cell: number;
  hits: number;
}
export type Thing = 'gem' | 'potion';
/** Everything a dungeon starts with. */
export interface Dungeon {
  floor: Floor;
  start: number;
  exit: number;
  monsters: readonly Monster[];
  things: ReadonlyMap<number, Thing>;
  /** Steps of the shortest way out. */
  route: number;
}

/** Up, right, down, left, or wait. */
export type Move = 0 | 1 | 2 | 3 | 4;
export type Event =
  | { what: 'hit' | 'kill'; id: number }
  | { what: 'bite'; id: number; hearts: number }
  | { what: 'gem' | 'potion' | 'exit' | 'dead' | 'wall' };

/** Fills a map with monsters, gems and potions. Null if there is no way from door to door. */
export function furnish(floor: Floor, monsters: number, seed: number): Dungeon | null {
  const ends = doors(floor);
  if (!ends) return null;
  const from = distances(floor, ends.start);
  if (from[ends.exit] < 0) return null;
  const next = dice(seed * 31 + 7);
  const free: number[] = [];
  from.forEach((far, i) => far > 0 && i !== ends.exit && free.push(i));
  /** Takes a random free cell out of those that are far enough from the door. */
  const take = (away: number): number | null => {
    const fit = free.filter((i) => from[i] >= away);
    if (!fit.length) return null;
    const cell = fit[Math.floor(next() * fit.length)];
    free.splice(free.indexOf(cell), 1);
    return cell;
  };
  const crowd: Monster[] = [];
  for (let id = 0; id < monsters; id++) {
    const cell = take(6);
    const roll = next();
    if (cell === null) break;
    const kind: Kind = roll < 0.5 ? 'slime' : roll < 0.82 ? 'bat' : 'ogre';
    crowd.push({ id, kind, cell, hits: KINDS[kind].hits });
  }
  const things = new Map<number, Thing>();
  for (const [thing, away] of [
    ['gem', 4],
    ['gem', 4],
    ['gem', 4],
    ['potion', 8],
  ] as const) {
    const cell = take(away);
    if (cell !== null) things.set(cell, thing);
  }
  return { floor, ...ends, monsters: crowd, things, route: from[ends.exit] };
}

/** One game in one dungeon. */
export class Game {
  readonly dungeon: Dungeon;
  you: number;
  hearts = HEARTS;
  gems = 0;
  turn = 0;
  over: 'out' | 'dead' | null = null;
  monsters: Monster[];
  things: Map<number, Thing>;
  private next: Dice;

  constructor(dungeon: Dungeon, seed: number) {
    this.dungeon = dungeon;
    this.you = dungeon.start;
    this.monsters = dungeon.monsters.map((m) => ({ ...m }));
    this.things = new Map(dungeon.things);
    this.next = dice(seed);
  }

  /** Plays one turn. Walking into a wall costs nothing. */
  play(move: Move): Event[] {
    if (this.over) return [];
    const { floor, exit } = this.dungeon;
    const events: Event[] = [];
    if (move !== 4) {
      const to = this.you + STEPS[move];
      const foe = this.monsters.find((m) => m.cell === to);
      if (foe) {
        foe.hits--;
        events.push({ what: foe.hits ? 'hit' : 'kill', id: foe.id });
        if (!foe.hits) this.monsters = this.monsters.filter((m) => m !== foe);
      } else if (!floor[to]) return [{ what: 'wall' }];
      else {
        this.you = to;
        const thing = this.things.get(to);
        if (thing === 'gem') this.gems++;
        if (thing === 'potion' && this.hearts < HEARTS)
          this.hearts = Math.min(HEARTS, this.hearts + 2);
        else if (thing === 'potion') return this.others(events); // Left for when it helps.
        if (thing) {
          this.things.delete(to);
          events.push({ what: thing });
        }
        if (to === exit) {
          this.over = 'out';
          this.turn++;
          return [...events, { what: 'exit' }];
        }
      }
    }
    return this.others(events);
  }

  private others(events: Event[]): Event[] {
    this.turn++;
    const { floor } = this.dungeon;
    const far = distances(floor, this.you);
    const taken = new Set(this.monsters.map((m) => m.cell));
    for (const m of this.monsters) {
      const { pace, nose, bite, drunk } = KINDS[m.kind];
      if ((this.turn + m.id) % pace || far[m.cell] > nose) continue;
      if (this.next() < drunk) {
        const to = m.cell + STEPS[Math.floor(this.next() * 4)];
        if (floor[to] && to !== this.you && !taken.has(to)) this.shift(m, to, taken);
        continue;
      }
      if (far[m.cell] === 1) {
        this.hearts = Math.max(0, this.hearts - bite);
        events.push({ what: 'bite', id: m.id, hearts: bite });
        if (!this.hearts) {
          this.over = 'dead';
          return [...events, { what: 'dead' }];
        }
        continue;
      }
      const to = STEPS.map((s) => m.cell + s).find(
        (i) => floor[i] && far[i] === far[m.cell] - 1 && !taken.has(i),
      );
      if (to !== undefined) this.shift(m, to, taken);
    }
    return events;
  }
  private shift(m: Monster, to: number, taken: Set<number>) {
    taken.delete(m.cell);
    taken.add(to);
    m.cell = to;
  }
}

export const spot = (cell: number): [number, number] => [cell % COLS, Math.floor(cell / COLS)];
