import { describe, expect, it } from 'vitest';
import { EXAMPLES } from './examples';
import { Game, HEARTS, KINDS, furnish, stateOf, type Dungeon, type Move, type Thing } from './game';
import {
  COLS,
  ROWS,
  STEPS,
  at,
  byExample,
  byRules,
  dice,
  doors,
  isEdge,
  learn,
  read,
  route,
  write,
} from './map';
import { BENCH, Bot, LEVELS, difficulty, pick, trials } from './workshop';

const SEEDS = Array.from({ length: 300 }, (_, i) => i + 1);
const share = (make: (seed: number) => boolean[]) =>
  SEEDS.filter((s) => route(make(s)) !== null).length / SEEDS.length;
const learned = (id: string, look: number) => {
  const habits = learn(read(EXAMPLES.find((e) => e.id === id)!.rows), look);
  return (seed: number) => byExample(habits, look, seed);
};

describe('the maps', () => {
  it('are closed all around, and the same for the same seed', () => {
    for (const make of [byRules, learned('castle', 10), learned('cave', 1)]) {
      expect(write(make(5))).toEqual(write(make(5)));
      for (const s of SEEDS) make(s).forEach((open, i) => isEdge(i) && expect(open).toBe(false));
    }
  });
  it('the drawings have the right size and a way out', () => {
    for (const e of EXAMPLES) {
      expect(e.rows).toHaveLength(ROWS);
      for (const row of e.rows) expect(row).toHaveLength(COLS);
      expect(route(read(e.rows))).toBeGreaterThan(20);
    }
  });
  it('from rules always have a way out', () => expect(share(byRules)).toBe(1));
  it('that are learned often have none, and fewer with a shorter look', () => {
    for (const id of ['castle', 'cave']) {
      const [short, long] = [share(learned(id, 1)), share(learned(id, 10))];
      expect(short).toBeLessThan(0.5);
      expect(long).toBeGreaterThan(short + 0.2);
      expect(long).toBeLessThan(0.9);
    }
  });
});

/** A corridor with what you want in it. */
function corridor(monsters: Dungeon['monsters'], length = 12): Dungeon {
  const floor = new Array<boolean>(COLS * ROWS).fill(false);
  for (let x = 1; x <= length; x++) floor[at(x, 5)] = true;
  return {
    floor,
    ...doors(floor)!,
    monsters,
    things: new Map(),
    traps: [],
    barrels: [],
    route: length - 1,
  };
}
const RIGHT: Move = 1;

describe('the game', () => {
  it('is won at the way out, and walls cost no turn', () => {
    const game = new Game(corridor([], 4), 1);
    expect(game.play(0)).toEqual([{ what: 'wall' }]);
    expect(game.turn).toBe(0);
    for (let i = 0; i < 3; i++) game.play(RIGHT);
    expect([game.over, game.turn]).toEqual(['out', 3]);
  });
  it('a slime dies of one hit, an ogre of three', () => {
    for (const [kind, hits] of [
      ['slime', 1],
      ['ogre', 3],
    ] as const) {
      const game = new Game(corridor([{ id: 0, kind, cell: at(2, 5), hits: KINDS[kind].hits }]), 1);
      for (let i = 0; i < hits; i++) {
        expect(game.monsters).toHaveLength(1);
        game.play(RIGHT);
      }
      expect(game.monsters).toHaveLength(0);
    }
  });
  it('a monster you ignore costs you the game', () => {
    const game = new Game(corridor([{ id: 0, kind: 'slime', cell: at(5, 5), hits: 1 }]), 1);
    for (let i = 0; i < 60 && !game.over; i++) game.play(4);
    expect([game.over, game.hearts]).toEqual(['dead', 0]);
  });
  it('a potion is kept until it helps', () => {
    const dungeon = { ...corridor([]), things: new Map([[at(2, 5), 'potion' as const]]) };
    const game = new Game(dungeon, 1);
    game.play(RIGHT);
    expect(game.things.size).toBe(1);
    game.play(3);
    game.hearts = 2;
    game.play(RIGHT);
    expect([game.hearts, game.things.size]).toEqual([Math.min(HEARTS, 4), 0]);
  });
  it('monsters and treasure stand where you can reach them', () => {
    const make = learned('cave', 10);
    for (const s of SEEDS.slice(0, 80)) {
      const d = furnish(make(s), 8, s);
      if (!d) continue;
      const cells = [...d.monsters.map((m) => m.cell), ...d.things.keys(), d.start, d.exit];
      expect(new Set(cells).size).toBe(cells.length);
      for (const c of cells) expect(d.floor[c]).toBe(true);
    }
  });
});

/** An open room, for what needs space. */
function hall(extra: Partial<Dungeon>): Dungeon {
  const floor = new Array<boolean>(COLS * ROWS).fill(false);
  for (let y = 3; y <= 9; y++) for (let x = 1; x <= 15; x++) floor[at(x, y)] = true;
  const base = { monsters: [], things: new Map(), traps: [], barrels: [], route: 14 };
  return { floor, start: at(1, 6), exit: at(15, 6), ...base, ...extra };
}
const WAIT: Move = 4;

describe('the traps', () => {
  it('warn on one turn and strike on the next', () => {
    const cell = at(2, 6);
    const spikes = { kind: 'spikes' as const, cell, over: [cell], every: 4, offset: 0 };
    const game = new Game(hall({ traps: [spikes] }), 1);
    game.play(RIGHT);
    expect([game.turn, stateOf(spikes, 1), game.danger(cell)]).toEqual([1, 0, false]);
    game.play(WAIT);
    expect([stateOf(spikes, 2), game.danger(cell), game.hearts]).toEqual([1, true, HEARTS]);
    expect(game.play(WAIT)).toContainEqual({ what: 'hurt', by: 'spikes', hearts: 1 });
    game.play(WAIT);
    expect(game.hearts).toBe(HEARTS - 1);
  });
  it('a barrel gives you time for two steps, and lights the next one', () => {
    const game = new Game(hall({ barrels: [at(3, 6), at(4, 6)] }), 1);
    game.play(RIGHT);
    expect(game.play(RIGHT)).toContainEqual({ what: 'light', cell: at(3, 6) });
    game.play(3);
    // From (1, 6) one step up is still two columns away from the barrel.
    expect(game.play(0)).toContainEqual({ what: 'blast', cell: at(3, 6) });
    expect(game.hearts).toBe(HEARTS);
    expect(game.danger(at(5, 6))).toBe(true);
    expect(game.play(WAIT)).toContainEqual({ what: 'blast', cell: at(4, 6) });
    expect(game.barrels.size).toBe(0);
  });
  it('an archer aims first, and hits what stands in the line', () => {
    const archer = { id: 0, kind: 'archer' as const, cell: at(7, 6), hits: 1 };
    const alone = new Game(hall({ monsters: [archer] }), 1);
    alone.play(WAIT);
    expect(alone.danger(alone.you)).toBe(true);
    expect(alone.play(WAIT)).toContainEqual({ what: 'hurt', by: 'arrow', hearts: 1 });
    const slime = { id: 1, kind: 'slime' as const, cell: at(5, 6), hits: 1 };
    const shared = new Game(hall({ monsters: [archer, slime] }), 1);
    shared.play(WAIT);
    expect(shared.play(WAIT)).toContainEqual({ what: 'kill', id: 1, by: 'arrow' });
  });
  it('a sword counts double and a shield takes two blows', () => {
    const things = new Map<number, Thing>([
      [at(2, 6), 'sword'],
      [at(3, 6), 'shield'],
    ]);
    const ogre = { id: 0, kind: 'ogre' as const, cell: at(4, 6), hits: 3 };
    const game = new Game(hall({ things, monsters: [ogre] }), 1);
    for (let i = 0; i < 4; i++) game.play(RIGHT);
    expect([game.sword, game.monsters.length, game.hearts]).toEqual([true, 0, HEARTS]);
  });
  it('nothing impossible happens in 400 games', { timeout: 20_000 }, () => {
    const cave = learned('cave', 10);
    for (let s = 1; s <= 400; s++) {
      const d = furnish(s % 2 ? byRules(s) : cave(s), 4 + (s % 14), s);
      if (!d) continue;
      const cells = [...d.monsters.map((m) => m.cell), ...d.things.keys(), ...d.barrels];
      expect(new Set(cells).size).toBe(cells.length);
      for (const c of d.traps.flatMap((t) => t.over))
        expect(d.floor[c] && c !== d.start && c !== d.exit).toBe(true);
      const game = new Game(d, s);
      const next = dice(s);
      const bot = new Bot(s);
      while (!game.over && game.turn < 150) {
        const move = next() < 0.5 ? bot.decide(game) : (Math.floor(next() * 5) as Move);
        const to = move === 4 ? game.you : game.you + STEPS[move];
        const seen = game.danger(to) || game.danger(game.you);
        const { hearts } = game;
        const events = game.play(move);
        const where = `game ${s}, turn ${game.turn}`;
        // Every trap and every arrow could be seen coming.
        if (!seen && events.some((e) => e.what === 'hurt')) throw new Error(`no warning, ${where}`);
        if (game.hearts > hearts && !events.some((e) => e.what === 'potion'))
          throw new Error(`hearts from nowhere, ${where}`);
        const all = [game.you, ...game.monsters.map((m) => m.cell), ...game.barrels.keys()];
        if (new Set(all).size !== all.length) throw new Error(`two in one cell, ${where}`);
        if (all.some((c) => !d.floor[c])) throw new Error(`in a wall, ${where}`);
      }
    }
  });
});

describe('the workshop', () => {
  it('gives what was asked for, on average, with both builders', { timeout: 30_000 }, () => {
    for (const make of [byRules, learned('cave', 10)])
      for (const level of LEVELS) {
        const got = [1, 2, 3, 4, 5, 6].map((seed) => {
          const list = [...trials(make, level, seed)];
          expect(list.filter((t) => t.dungeon)).toHaveLength(BENCH);
          return list[pick(list, level)].lose;
        });
        const mean = got.reduce((a, b) => a + b) / got.length;
        expect(Math.abs(mean - level.lose)).toBeLessThan(0.12);
      }
  });
  it('an empty dungeon is no danger', () => expect(difficulty(corridor([]), 1)).toBe(0));
});

describe('what the page says', () => {
  it('about one castle in four has no way through', () =>
    expect(Math.abs(share(learned('castle', 10)) - 0.75)).toBeLessThan(0.05));
  it('maps with almost as many monsters can be very different', { timeout: 20_000 }, () => {
    // Pairs of maps from one batch with at most one monster of difference.
    let wide = 0;
    let batches = 0;
    for (let seed = 1; seed <= 10; seed++) {
      const good = [...trials(byRules, LEVELS[1], seed)].filter((t) => t.dungeon);
      const gap = Math.max(...good.slice(1).map((t, i) => Math.abs(t.lose - good[i].lose)));
      batches++;
      if (gap > 0.3) wide++;
    }
    expect(wide / batches).toBeGreaterThan(0.8);
  });
});
