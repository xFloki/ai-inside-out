import { describe, expect, it } from 'vitest';
import { EXAMPLES } from './examples';
import { Game, HEARTS, KINDS, furnish, type Dungeon, type Move } from './game';
import {
  COLS,
  ROWS,
  at,
  byExample,
  byRules,
  doors,
  isEdge,
  learn,
  read,
  route,
  write,
} from './map';
import { BENCH, LEVELS, difficulty, pick, trials } from './workshop';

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
  return { floor, ...doors(floor)!, monsters, things: new Map(), route: length - 1 };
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

describe('the workshop', () => {
  it('gives what was asked for, on average, with both builders', () => {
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
  it('maps with almost as many monsters can be very different', () => {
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
