/**
 * Unlit in the browser: the rules and the association bots, so that you can take a seat.
 *
 * A port of lessons/m13_capstones/c05_secret_word/{game,bots}.py. The export writes 24
 * matches the Python bots played, and live.test.ts checks that this file plays the same
 * moves. As in Python, a bot receives a View, and the unlit's view has no secret in it.
 */
import { argmax, softmax } from '@core/math';
import type { Match, Outcome, Turn } from './replay';

export interface Pack {
  topic: string;
  candidates: string[];
  clues: string[];
  /** strength[clue][candidate], a cosine similarity between 0 and 1. */
  strength: number[][];
}

export interface LiveFile {
  embedding_model: string;
  belief_temperature: number;
  caution: Record<string, number>;
  players: string[];
  rounds: number;
  packs: Pack[];
  reference: {
    topic: string;
    secret: string;
    unlit: string;
    first: number;
    clues: string[];
    votes: Record<string, string>;
    final_guess: string | null;
    outcome: Outcome;
  }[];
}

export interface Setup {
  pack: Pack;
  secret: string;
  players: string[];
  unlit: string;
  /** Speaking order. */
  order: string[];
}

export interface SaidClue {
  player: string;
  word: string;
}

/** What one player may know. `secret` is null for the unlit. */
export interface View {
  me: string;
  secret: string | null;
  pack: Pack;
  players: string[];
  clues: SaidClue[];
}

export function viewFor(setup: Setup, me: string, clues: SaidClue[]): View {
  const secret = me === setup.unlit ? null : setup.secret;
  return { me, secret, pack: setup.pack, players: setup.players, clues };
}

const normalize = (word: string) => word.toLowerCase().replace(/[^a-z]/g, '');

/** Rows of the clue vocabulary that may still be said: not on the table, not used. */
export function legalRows(pack: Pack, clues: SaidClue[]): number[] {
  const used = new Set(clues.map((clue) => normalize(clue.word)));
  const table = pack.candidates.map(normalize);
  return pack.clues.flatMap((word, row) => {
    const said = normalize(word);
    const close = table.some((name) => said.startsWith(name) || name.startsWith(said));
    return close || used.has(said) ? [] : [row];
  });
}

const rowsOf = (pack: Pack, clues: SaidClue[]): number[] =>
  clues.map((clue) => pack.clues.indexOf(clue.word)).filter((row) => row >= 0);

/** Probability of each candidate being the secret, given the clues heard. */
export function belief(pack: Pack, rows: number[], temperature: number): number[] {
  const scores = pack.candidates.map((_, j) =>
    rows.reduce((total, row) => total + pack.strength[row][j], 0),
  );
  return softmax(scores, temperature);
}

export const beliefFrom = (pack: Pack, clues: SaidClue[], temperature: number): number[] =>
  belief(pack, rowsOf(pack, clues), temperature);

/** Certain when lit, a belief from the others' clues when unlit. */
function weights(view: View, temperature: number): number[] {
  if (view.secret !== null) return view.pack.candidates.map((word) => Number(word === view.secret));
  return beliefFrom(
    view.pack,
    view.clues.filter((clue) => clue.player !== view.me),
    temperature,
  );
}

const dot = (a: number[], b: number[]) => a.reduce((total, x, i) => total + x * b[i], 0);

function fitOf(view: View, player: string, w: number[]): number {
  const rows = rowsOf(
    view.pack,
    view.clues.filter((clue) => clue.player === player),
  );
  if (rows.length === 0) return 0;
  return rows.reduce((total, row) => total + dot(view.pack.strength[row], w), 0) / rows.length;
}

function mostSuspicious(view: View, temperature: number): string | null {
  const w = weights(view, temperature);
  let worst: string | null = null;
  let worstFit = Infinity;
  for (const player of view.players) {
    if (player === view.me || !view.clues.some((clue) => clue.player === player)) continue;
    const fit = fitOf(view, player, w);
    if (fit < worstFit) [worst, worstFit] = [player, fit];
  }
  return worst;
}

/** How well a clue fits the secret, and how much a listener would then believe in it. */
export function weigh(
  pack: Pack,
  clues: SaidClue[],
  row: number,
  secret: string,
  temperature: number,
): { fit: number; leak: number } {
  const j = pack.candidates.indexOf(secret);
  return {
    fit: pack.strength[row][j],
    leak: belief(pack, [...rowsOf(pack, clues), row], temperature)[j],
  };
}

export interface BotMove {
  word: string;
  note: string;
  belief?: string;
  suspect?: string;
}

const pct = (p: number) => `${Math.round(p * 100)}%`;

export function botClue(view: View, caution: number, temperature: number): BotMove {
  const { pack, clues, secret } = view;
  const legal = legalRows(pack, clues);
  if (secret !== null) {
    let best = { row: legal[0], fit: 0, leak: 0, value: -Infinity };
    for (const row of legal) {
      const { fit, leak } = weigh(pack, clues, row, secret, temperature);
      const value = fit - caution * leak;
      if (value > best.value) best = { row, fit, leak, value };
    }
    const word = pack.clues[best.row];
    return {
      word,
      note: `“${word}” fits ${secret} at ${best.fit.toFixed(2)}. After it, a listener would put ${pct(best.leak)} on ${secret}.`,
      suspect: mostSuspicious(view, temperature) ?? undefined,
    };
  }
  const probs = weights(view, temperature);
  const word = pack.clues[legal[argmax(legal.map((row) => dot(pack.strength[row], probs)))]];
  const guess = pack.candidates[argmax(probs)];
  const heard = clues.some((clue) => clue.player !== view.me);
  return {
    word,
    note: heard
      ? `The clues point to ${guess} (${pct(Math.max(...probs))}), and “${word}” fits what is likely.`
      : `No clues to go on, so a word that fits the whole topic: ${word}.`,
    belief: guess,
  };
}

export function botVote(view: View, temperature: number): { target: string; note: string } {
  const target =
    mostSuspicious(view, temperature) ?? view.players.filter((player) => player !== view.me)[0];
  const about = view.secret ?? 'the word I believe in';
  const fit = fitOf(view, target, weights(view, temperature));
  return { target, note: `${target}’s clues fit ${about} worst (${fit.toFixed(2)}).` };
}

export function botGuess(view: View, temperature: number): string {
  return view.pack.candidates[argmax(weights(view, temperature))];
}

/** Strictly more votes than anyone else: a tie lets the unlit go. */
export function isCaught(votes: Record<string, string>, unlit: string): boolean {
  const counts: Record<string, number> = {};
  for (const target of Object.values(votes)) counts[target] = (counts[target] ?? 0) + 1;
  const against = counts[unlit] ?? 0;
  return (
    Object.entries(counts).every(([player, n]) => player === unlit || n < against) && against > 0
  );
}

// ── A game in progress ──────────────────────────────────────────────────────────

export type Need = 'clue' | 'vote' | 'guess' | null;

export interface Game {
  setup: Setup;
  clues: (SaidClue & { note: string; belief?: string; suspect?: string })[];
  votes: Record<string, string>;
  notes: Record<string, string>;
  guess: string | null;
}

export const newGame = (setup: Setup): Game => ({
  setup,
  clues: [],
  votes: {},
  notes: {},
  guess: null,
});

const N_CLUES = 8;

/** Play bot moves until the game needs the human (or is over). `human` null: all bots. */
export function advance(game: Game, live: LiveFile, human: string | null): Game {
  const { setup } = game;
  const tau = live.belief_temperature;
  const clues = [...game.clues];
  while (clues.length < N_CLUES) {
    const player = setup.order[clues.length % setup.order.length];
    if (player === human) return { ...game, clues };
    const { word, ...rest } = botClue(
      viewFor(setup, player, clues),
      live.caution[player] ?? 0.2,
      tau,
    );
    clues.push({ player, word, ...rest });
  }
  let next: Game = { ...game, clues };
  if (human !== null && !next.votes[human]) return next;
  if (Object.keys(next.votes).length < setup.players.length) {
    const votes: Record<string, string> = {};
    const notes: Record<string, string> = {};
    for (const player of setup.order) {
      if (player === human) votes[player] = next.votes[player];
      else {
        const vote = botVote(viewFor(setup, player, clues), tau);
        votes[player] = vote.target;
        notes[player] = vote.note;
      }
    }
    next = { ...next, votes, notes };
  }
  if (isCaught(next.votes, setup.unlit) && next.guess === null && setup.unlit !== human) {
    next = { ...next, guess: botGuess(viewFor(setup, setup.unlit, clues), tau) };
  }
  return next;
}

export function needOf(game: Game, human: string): Need {
  if (game.clues.length < N_CLUES) return 'clue';
  if (!game.votes[human]) return 'vote';
  if (game.guess === null && game.setup.unlit === human && isCaught(game.votes, human))
    return 'guess';
  return null;
}

export function outcomeOf(game: Game): Outcome {
  if (!isCaught(game.votes, game.setup.unlit)) return 'unlit_escape';
  return game.guess === game.setup.secret ? 'unlit_steal' : 'lit_win';
}

/** The game in the shape of a recorded match, so both pieces share the replay logic. */
export function asMatch(game: Game): Match {
  const { setup } = game;
  const blank = {
    rejected: [],
    forfeited: false,
    context: 0,
    input_tokens: 0,
    output_tokens: 0,
    seconds: 0,
  };
  const turns: Turn[] = game.clues.map((clue, i) => ({
    ...blank,
    player: clue.player,
    phase: 'clue',
    round: 1 + Math.floor(i / setup.order.length),
    clue: clue.word,
    note: clue.note,
    belief: clue.belief,
    suspect: clue.suspect,
  }));
  for (const player of setup.order) {
    if (game.votes[player]) {
      turns.push({
        ...blank,
        player,
        phase: 'vote',
        round: 2,
        vote: game.votes[player],
        note: game.notes[player],
      });
    }
  }
  if (game.guess)
    turns.push({ ...blank, player: setup.unlit, phase: 'guess', round: 2, guess: game.guess });
  const tally = Object.fromEntries(
    setup.players.map((p) => [
      p,
      Object.values(game.votes).filter((target) => target === p).length,
    ]),
  );
  return {
    id: 'live',
    seed: 0,
    model: '',
    temperature: 0,
    seconds: 0,
    contexts: {},
    setup: {
      topic: setup.pack.topic,
      candidates: setup.pack.candidates,
      secret: setup.secret,
      players: setup.players,
      unlit: setup.unlit,
      order: setup.order,
    },
    turns,
    votes: game.votes,
    tally,
    caught: isCaught(game.votes, setup.unlit),
    final_guess: game.guess,
    outcome: outcomeOf(game),
  };
}
