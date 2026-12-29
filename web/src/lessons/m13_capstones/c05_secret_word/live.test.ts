import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { placeBubbles } from './bubbles';
import {
  advance,
  asMatch,
  belief,
  isCaught,
  legalRows,
  needOf,
  newGame,
  outcomeOf,
  viewFor,
  type LiveFile,
  type Setup,
} from './live';
import {
  STEPS,
  VOTE,
  REVEAL,
  frameAt,
  replyLines,
  splitSystemPrompt,
  type MatchesFile,
} from './replay';

const DATA = new URL('../../../../public/data/m13_capstones/c05_secret_word/', import.meta.url);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;
const live = read<LiveFile>('live.json');
const recorded = read<MatchesFile>('matches.json');

function setupOf(reference: LiveFile['reference'][number]): Setup {
  const pack = live.packs.find((p) => p.topic === reference.topic)!;
  const n = live.players.length;
  const order = live.players.map((_, i) => live.players[(reference.first + i) % n]);
  return { pack, secret: reference.secret, players: live.players, unlit: reference.unlit, order };
}

describe('the browser bots', () => {
  it('play the same matches as the Python bots, move by move', () => {
    for (const reference of live.reference) {
      const game = advance(newGame(setupOf(reference)), live, null);
      expect(game.clues.map((clue) => clue.word)).toEqual(reference.clues);
      expect(game.votes).toEqual(reference.votes);
      expect(game.guess).toEqual(reference.final_guess);
      expect(outcomeOf(game)).toBe(reference.outcome);
    }
  });

  it('never see the secret when they are unlit', () => {
    const setup = setupOf(live.reference[0]);
    expect(viewFor(setup, setup.unlit, []).secret).toBeNull();
  });

  it('start from an even belief', () => {
    for (const p of belief(live.packs[0], [], live.belief_temperature))
      expect(p).toBeCloseTo(1 / 8);
  });

  it('cannot say a word on the table or a used clue', () => {
    const pack = live.packs[0];
    const used = [{ player: 'Pip', word: pack.clues[0] }];
    const words = legalRows(pack, used).map((row) => pack.clues[row]);
    expect(words).not.toContain(pack.clues[0]);
    expect(words).not.toContain('pancake'); // starts with "pan", which is on the table
  });
});

describe('a game with a human seat', () => {
  it('stops for each decision and ends', () => {
    const reference = live.reference[1];
    const setup = setupOf(reference);
    let game = advance(newGame(setup), live, 'Pip');
    for (let i = 0; i < 2; i++) {
      expect(needOf(game, 'Pip')).toBe('clue');
      const row = legalRows(setup.pack, game.clues)[0];
      const word = setup.pack.clues[row];
      game = advance(
        { ...game, clues: [...game.clues, { player: 'Pip', word, note: '' }] },
        live,
        'Pip',
      );
    }
    expect(needOf(game, 'Pip')).toBe('vote');
    game = advance({ ...game, votes: { Pip: 'Tock' } }, live, 'Pip');
    expect(Object.keys(game.votes)).toHaveLength(4);
    expect(needOf(game, 'Pip')).toBeNull();
    expect(asMatch(game).turns.length).toBeGreaterThanOrEqual(12);
  });

  it('lets the unlit go on a tie', () => {
    expect(isCaught({ a: 'x', b: 'x', c: 'y', x: 'y' }, 'x')).toBe(false);
    expect(isCaught({ a: 'x', b: 'x', c: 'y', x: 'a' }, 'x')).toBe(true);
  });
});

describe('the replay', () => {
  it('shows more of the match at every step and reveals the unlit only after the vote', () => {
    for (const match of recorded.matches) {
      for (let step = 0; step < STEPS; step++) {
        const frame = frameAt(match, step);
        expect(frame.clues).toHaveLength(Math.min(step, 8));
        expect(frame.revealed).toBe(step >= REVEAL);
        if (step < VOTE) expect(frame.votes).toEqual({});
        else expect(frame.votes).toEqual(match.votes);
      }
    }
  });

  it('finds the role paragraph and the labeled lines in every recorded context', () => {
    for (const match of recorded.matches) {
      for (const name of match.setup.players) {
        const { role } = splitSystemPrompt(match.contexts[name][0].content);
        expect(role).toContain(name === match.setup.unlit ? 'UNLIT' : `"${match.setup.secret}"`);
      }
      const answer = match.contexts[match.turns[0].player][match.turns[0].context].content;
      expect(replyLines(answer).map((line) => line.label)).toContain('CLUE');
    }
  });
});

describe('speech bubbles', () => {
  it('never overlap', () => {
    const heads = [
      { x: 60, y: 160 },
      { x: 110, y: 150 },
      { x: 170, y: 140 },
      { x: 230, y: 160 },
    ];
    const bubbles = placeBubbles(
      heads.map((head) => ({ ...head, word: 'leftovers', second: '' })),
      320,
    );
    for (let i = 0; i < 4; i++) {
      for (let j = i + 1; j < 4; j++) {
        const [a, b] = [bubbles[i]!, bubbles[j]!];
        const apart =
          Math.abs(a.x - b.x) >= (a.width + b.width) / 2 ||
          a.y <= b.y - b.height ||
          b.y <= a.y - a.height;
        expect(apart).toBe(true);
      }
    }
  });
});
