/**
 * The rules of the game, one turn at a time: you act, then the traps, and then every monster. You
 * and the simulated players use this same code. No clock and no drawing.
 */
import { COLS, STEPS, dice, distances, doors, type Dice, type Floor } from './map.ts';

export const HEARTS = 5;
export type Kind = 'slime' | 'bat' | 'archer' | 'ogre';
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
    about: 'One hit. Fast, but half of the time it flies where it likes.',
  },
  archer: {
    name: 'Archer',
    hits: 1,
    bite: 1,
    pace: 1,
    nose: 8,
    drunk: 0,
    about:
      'One hit. Aims for a turn and then shoots: leave the red line, or let a monster stand in it.',
  },
  ogre: {
    name: 'Ogre',
    hits: 3,
    bite: 2,
    pace: 2,
    nose: 6,
    drunk: 0,
    about: 'Three hits, and it takes two hearts at a time. Lead it to a barrel.',
  },
};
/** Nobody notices you from further away than this. */
const NOSE = Math.max(...Object.values(KINDS).map((k) => k.nose));
/** How far an arrow flies. */
export const SHOT = 6;

export interface Monster {
  id: number;
  kind: Kind;
  cell: number;
  hits: number;
  /** An archer that has drawn its bow: the direction it will shoot in, as a step. */
  aim?: number;
  /** Turns until it can draw again. */
  rest?: number;
}
/** What lies on the floor. The sword and the shield come in a chest. */
export type Thing = 'gem' | 'potion' | 'sword' | 'shield';

/** Spikes and vents strike by the clock: they warn on one turn and hurt on the next. */
export interface Trap {
  kind: 'spikes' | 'fire';
  /** The cell of the spikes, or the wall the fire comes from. */
  cell: number;
  /** The cells it hurts. */
  over: readonly number[];
  every: number;
  offset: number;
}
/** 0: quiet. 1: about to strike. 2: striking now. */
export function stateOf(trap: Trap, turn: number): 0 | 1 | 2 {
  const left = trap.every - 1 - ((turn + trap.offset) % trap.every);
  return left === 0 ? 2 : left === 1 ? 1 : 0;
}

/** Everything a dungeon starts with. */
export interface Dungeon {
  floor: Floor;
  start: number;
  exit: number;
  monsters: readonly Monster[];
  things: ReadonlyMap<number, Thing>;
  traps: readonly Trap[];
  barrels: readonly number[];
  /** Steps of the shortest way out. */
  route: number;
}

/** Up, right, down, left, or wait. */
export type Move = 0 | 1 | 2 | 3 | 4;
export type Harm = 'spikes' | 'fire' | 'blast' | 'arrow';
export type Event =
  /** `by` is missing when you did it with your own hands. */
  | { what: 'hit' | 'kill'; id: number; by?: Harm }
  | { what: 'bite'; id: number; hearts: number }
  | { what: 'hurt'; by: Harm; hearts: number }
  | { what: 'light' | 'blast'; cell: number }
  | { what: 'shot'; from: number; to: number }
  | { what: 'gem' | 'potion' | 'sword' | 'shield' | 'block' | 'exit' | 'dead' | 'wall' };

const AROUND = [-COLS - 1, -COLS, 1 - COLS, -1, 0, 1, COLS - 1, COLS, COLS + 1];

/** Fills a map with monsters, traps and treasure. Null if there is no way from door to door. */
export function furnish(floor: Floor, monsters: number, seed: number): Dungeon | null {
  const ends = doors(floor);
  if (!ends) return null;
  const from = distances(floor, ends.start);
  const route = from[ends.exit];
  if (route < 0) return null;
  const next = dice(seed * 31 + 7);
  const free = new Set<number>();
  from.forEach((far, i) => far > 0 && i !== ends.exit && free.add(i));
  /** Takes a random free cell out of those that fit. */
  const take = (fits: (cell: number) => boolean): number | null => {
    const fit = [...free].filter(fits);
    if (!fit.length) return null;
    const cell = fit[Math.floor(next() * fit.length)];
    free.delete(cell);
    return cell;
  };
  const crowd: Monster[] = [];
  for (let id = 0; id < monsters; id++) {
    const cell = take((i) => from[i] >= 6);
    const roll = next();
    if (cell === null) break;
    const kind: Kind = roll < 0.42 ? 'slime' : roll < 0.7 ? 'bat' : roll < 0.86 ? 'archer' : 'ogre';
    crowd.push({ id, kind, cell, hits: KINDS[kind].hits });
  }

  const things = new Map<number, Thing>();
  const put = (thing: Thing, away: number) => {
    const cell = take((i) => from[i] >= away);
    if (cell !== null) things.set(cell, thing);
  };
  for (let i = 0; i < 3; i++) put('gem', 4);
  put('potion', 8);
  put(next() < 0.5 ? 'sword' : 'shield', 4);

  // Barrels need room around them, so that they never plug a corridor.
  const barrels: number[] = [];
  for (let i = 0; i < 2 + (monsters >> 3); i++) {
    const cell = take((c) => from[c] >= 4 && AROUND.every((d) => floor[c + d]));
    if (cell !== null) barrels.push(cell);
  }

  // Half of the spikes lie on the shortest way out, where you will meet them.
  const back = distances(floor, ends.exit);
  const onWay = (i: number) => from[i] + back[i] === route;
  const traps: Trap[] = [];
  const offset = (every: number) => Math.floor(next() * every);
  for (let i = 0; i < 2 + Math.round(monsters / 3); i++) {
    const cell = take((c) => from[c] >= 3 && back[c] >= 2 && (i % 2 === 1 || onWay(c)));
    if (cell !== null)
      traps.push({ kind: 'spikes', cell, over: [cell], every: 4, offset: offset(4) });
  }
  // A vent sits in a wall and breathes fire over up to three cells in front of it.
  const vents: { cell: number; over: number[] }[] = [];
  floor.forEach((open, cell) => {
    if (open || from[cell] >= 0) return;
    for (const step of STEPS) {
      const over: number[] = [];
      for (let c = cell + step; over.length < 3 && from[c] >= 3 && back[c] >= 2; c += step)
        over.push(c);
      if (over.length === 3 && over.every((c) => !things.has(c))) vents.push({ cell, over });
    }
  });
  for (let i = 0; i < 1 + Number(monsters >= 9) && vents.length; i++) {
    const [vent] = vents.splice(Math.floor(next() * vents.length), 1);
    if (traps.some((t) => t.kind === 'fire' && t.over.some((c) => vent.over.includes(c)))) continue;
    traps.push({ kind: 'fire', ...vent, every: 5, offset: offset(5) });
  }
  return { floor, ...ends, monsters: crowd, things, traps, barrels, route };
}

/** One game in one dungeon. */
export class Game {
  readonly dungeon: Dungeon;
  you: number;
  hearts = HEARTS;
  gems = 0;
  sword = false;
  shield = 0;
  turn = 0;
  over: 'out' | 'dead' | null = null;
  monsters: Monster[];
  things: Map<number, Thing>;
  /** Turns until each barrel goes off, or null while nobody has touched it. */
  barrels: Map<number, number | null>;
  /** Where one can walk: the floor without the barrels. A new list every time it changes. */
  open: boolean[];
  private next: Dice;
  private events: Event[] = [];

  constructor(dungeon: Dungeon, seed: number) {
    this.dungeon = dungeon;
    this.you = dungeon.start;
    this.monsters = dungeon.monsters.map((m) => ({ ...m }));
    this.things = new Map(dungeon.things);
    this.barrels = new Map(dungeon.barrels.map((cell) => [cell, null]));
    this.open = this.walkable();
    this.next = dice(seed);
  }
  private walkable = () => this.dungeon.floor.map((f, i) => f && !this.barrels.has(i));

  /** Whether a trap, a barrel or an arrow you can see coming strikes this cell on the next turn. */
  danger(cell: number): boolean {
    return (
      this.dungeon.traps.some((t) => stateOf(t, this.turn) === 1 && t.over.includes(cell)) ||
      [...this.barrels].some(([b, fuse]) => fuse === 1 && AROUND.some((d) => b + d === cell)) ||
      this.monsters.some((m) => m.aim && this.lineOf(m.cell, m.aim).includes(cell))
    );
  }
  /** The cells an arrow would cross, up to the first wall or barrel. */
  lineOf(cell: number, step: number): number[] {
    const line: number[] = [];
    for (let c = cell + step; line.length < SHOT && this.open[c]; c += step) line.push(c);
    return line;
  }

  /** Plays one turn. Walking into a wall costs nothing. */
  play(move: Move): Event[] {
    if (this.over) return [];
    this.events = [];
    if (move !== 4) {
      const to = this.you + STEPS[move];
      const foe = this.monsters.find((m) => m.cell === to);
      if (foe) this.strike(foe, this.sword ? 2 : 1);
      else if (this.barrels.has(to)) {
        if (this.barrels.get(to) === null) {
          this.barrels.set(to, 3);
          this.events.push({ what: 'light', cell: to });
        }
      } else if (!this.open[to]) return [{ what: 'wall' }];
      else if (this.walk(to)) return this.events;
    }
    this.turn++;
    this.springTraps();
    if (!this.over) this.moveMonsters();
    return this.events;
  }

  /** Moves you, and picks up what is there. True if that was the way out. */
  private walk(to: number): boolean {
    this.you = to;
    const thing = this.things.get(to);
    // A potion is left for when it helps.
    if (thing && !(thing === 'potion' && this.hearts === HEARTS)) {
      if (thing === 'gem') this.gems++;
      if (thing === 'potion') this.hearts = Math.min(HEARTS, this.hearts + 2);
      if (thing === 'sword') this.sword = true;
      if (thing === 'shield') this.shield = 2;
      this.things.delete(to);
      this.events.push({ what: thing });
    }
    if (to !== this.dungeon.exit) return false;
    this.over = 'out';
    this.turn++;
    this.events.push({ what: 'exit' });
    return true;
  }

  private strike(m: Monster, hits: number, by?: Harm) {
    m.hits -= hits;
    this.events.push({ what: m.hits > 0 ? 'hit' : 'kill', id: m.id, by });
    if (m.hits <= 0) this.monsters = this.monsters.filter((x) => x !== m);
  }
  /** Takes hearts from you, unless the shield is in the way. */
  private suffer(hearts: number, event: Event) {
    if (this.over) return;
    if (this.shield) {
      this.shield--;
      this.events.push({ what: 'block' });
      return;
    }
    this.hearts = Math.max(0, this.hearts - hearts);
    this.events.push(event);
    if (this.hearts) return;
    this.over = 'dead';
    this.events.push({ what: 'dead' });
  }
  /** A trap does not care who stands there. */
  private burn(cells: readonly number[], hearts: number, by: Harm) {
    for (const m of this.monsters)
      // Bats fly over spikes.
      if (cells.includes(m.cell) && !(by === 'spikes' && m.kind === 'bat'))
        this.strike(m, hearts, by);
    if (cells.includes(this.you)) this.suffer(hearts, { what: 'hurt', by, hearts });
  }
  private springTraps() {
    for (const [cell, fuse] of this.barrels) if (fuse !== null) this.barrels.set(cell, fuse - 1);
    for (const trap of this.dungeon.traps) {
      if (stateOf(trap, this.turn) !== 2) continue;
      this.burn(trap.over, 1, trap.kind);
      if (trap.kind === 'fire') this.ignite(trap.over);
    }
    // One blast lights the barrels next to it, which go off on the next turn.
    for (const [cell, fuse] of [...this.barrels]) {
      if (fuse === null || fuse > 0) continue;
      this.barrels.delete(cell);
      this.open = this.walkable();
      this.events.push({ what: 'blast', cell });
      const reach = AROUND.map((d) => cell + d);
      this.burn(reach, 2, 'blast');
      this.ignite(reach);
    }
  }
  private ignite(cells: readonly number[]) {
    for (const cell of cells)
      if (this.barrels.get(cell) === null) {
        this.barrels.set(cell, 1);
        this.events.push({ what: 'light', cell });
      }
  }

  private moveMonsters() {
    if (!this.monsters.length) return;
    const far = distances(this.open, this.you, NOSE);
    const taken = new Set(this.monsters.map((m) => m.cell));
    for (const m of [...this.monsters]) {
      if (this.over) return;
      if (!this.monsters.includes(m)) continue; // An arrow got it earlier in this turn.
      const { pace, nose, bite, drunk } = KINDS[m.kind];
      if (m.aim) {
        this.shoot(m, m.aim);
        m.aim = undefined;
        m.rest = 2;
        continue;
      }
      if (m.rest) {
        m.rest--;
        continue;
      }
      if ((this.turn + m.id) % pace || far[m.cell] < 0 || far[m.cell] > nose) continue;
      if (m.kind === 'archer') {
        const aim = STEPS.find((s) => this.lineOf(m.cell, s).includes(this.you));
        if (aim) {
          m.aim = aim;
          continue;
        }
      }
      if (this.next() < drunk) {
        const to = m.cell + STEPS[Math.floor(this.next() * 4)];
        if (this.open[to] && to !== this.you && !taken.has(to)) this.shift(m, to, taken);
        continue;
      }
      if (far[m.cell] === 1) {
        this.suffer(bite, { what: 'bite', id: m.id, hearts: bite });
        continue;
      }
      const to = STEPS.map((s) => m.cell + s).find(
        (i) => this.open[i] && far[i] === far[m.cell] - 1 && !taken.has(i),
      );
      if (to !== undefined) this.shift(m, to, taken);
    }
  }
  private shoot(m: Monster, step: number) {
    const line = this.lineOf(m.cell, step);
    const stop = line.find((c) => c === this.you || this.monsters.some((x) => x.cell === c));
    const end = stop ?? line.at(-1) ?? m.cell;
    this.events.push({ what: 'shot', from: m.cell, to: end });
    if (stop === undefined) return void this.ignite([end + step]);
    if (stop === this.you) this.suffer(1, { what: 'hurt', by: 'arrow', hearts: 1 });
    else
      this.strike(
        this.monsters.find((x) => x.cell === stop)!,
        1,
        'arrow',
      );
  }
  private shift(m: Monster, to: number, taken: Set<number>) {
    taken.delete(m.cell);
    taken.add(to);
    m.cell = to;
  }
}

export const spot = (cell: number): [number, number] => [cell % COLS, Math.floor(cell / COLS)];
