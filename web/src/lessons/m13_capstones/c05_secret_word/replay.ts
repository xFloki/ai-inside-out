/**
 * A recorded match of Unlit, and what is visible at each moment of its replay.
 *
 * The recording is written by lessons/m13_capstones/c05_secret_word/record.py and
 * exported unchanged. Everything the scene draws is a pure function of the match
 * and the timeline's step, which is what `frameAt` computes.
 */

export type Phase = 'clue' | 'vote' | 'guess';
export type Outcome = 'lit_win' | 'unlit_steal' | 'unlit_escape';

export interface Rejected {
  note?: string;
  clue?: string;
  vote?: string;
  guess?: string;
  suspect?: string;
  belief?: string;
  why: string;
}

export interface Turn {
  player: string;
  phase: Phase;
  round: number;
  note?: string;
  /** Private: who a lit player suspects when it speaks. */
  suspect?: string;
  /** Private: the word the unlit thinks is the secret when it speaks. */
  belief?: string;
  clue?: string;
  vote?: string;
  guess?: string;
  rejected: Rejected[];
  forfeited: boolean;
  /** The model read `contexts[player].slice(0, context)` and answered with the next message. */
  context: number;
  input_tokens: number;
  output_tokens: number;
  seconds: number;
}

export interface ContextMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export interface Match {
  id: string;
  seed: number;
  model: string;
  temperature: number;
  seconds: number;
  setup: {
    topic: string;
    candidates: string[];
    secret: string;
    players: string[];
    unlit: string;
    order: string[];
  };
  turns: Turn[];
  contexts: Record<string, ContextMessage[]>;
  votes: Record<string, string>;
  tally: Record<string, number>;
  caught: boolean;
  final_guess: string | null;
  outcome: Outcome;
}

export interface MatchesFile {
  model: string;
  players: string[];
  rounds: number;
  matches: Match[];
}

/** The replay has the same twelve steps for every match. */
export const STEP_LABELS = [
  'Deal',
  'Clue 1',
  'Clue 2',
  'Clue 3',
  'Clue 4',
  'Clue 5',
  'Clue 6',
  'Clue 7',
  'Clue 8',
  'Vote',
  'Lanterns open',
  'Ending',
] as const;
export const STEPS = STEP_LABELS.length;
export const DEAL = 0;
export const FIRST_CLUE = 1;
export const VOTE = 9;
export const REVEAL = 10;
export const ENDING = 11;
const N_CLUES = VOTE - FIRST_CLUE;

export interface ShownClue {
  player: string;
  round: number;
  word: string;
}

export interface Frame {
  step: number;
  /** Clues already said out loud, in order. */
  clues: ShownClue[];
  /** The clue turn being played in this step, if any. */
  speaking: Turn | null;
  /** Votes already cast and visible, voter -> target. */
  votes: Record<string, string>;
  /** True once the lanterns are open: everyone sees who is unlit. */
  revealed: boolean;
  /** True on the last step: the unlit's last guess (if caught) and the result. */
  ended: boolean;
  /** For each player, the last of its turns that has happened by now (index into turns). */
  latest: Record<string, number>;
}

export function clueTurns(match: Match): Turn[] {
  return match.turns.filter((turn) => turn.phase === 'clue');
}

export function voteTurns(match: Match): Turn[] {
  return match.turns.filter((turn) => turn.phase === 'vote');
}

export function guessTurn(match: Match): Turn | null {
  return match.turns.find((turn) => turn.phase === 'guess') ?? null;
}

/**
 * What is on the table at a step. `stepT` (0 to 1 inside the step) matters in two
 * places: a clue is heard a third of the way into its step, after the speaker has
 * stood up, and the four votes land one after another.
 */
export function frameAt(match: Match, step: number, stepT = 1): Frame {
  const clues = clueTurns(match);
  const votes = voteTurns(match);
  const speakingIndex = step >= FIRST_CLUE && step < VOTE ? step - FIRST_CLUE : -1;
  const heard =
    step < FIRST_CLUE ? 0 : Math.min(N_CLUES, step - FIRST_CLUE + (stepT >= CLUE_AT ? 1 : 0));

  const cast = step < VOTE ? 0 : step > VOTE ? votes.length : votesCastAt(stepT, votes.length);
  const shownVotes: Record<string, string> = {};
  for (const turn of votes.slice(0, cast)) if (turn.vote) shownVotes[turn.player] = turn.vote;

  // Turns are recorded in play order: eight clues, four votes, then the last guess if there is one.
  let done = 0;
  if (step >= ENDING) done = match.turns.length;
  else if (step >= VOTE) done = N_CLUES + cast;
  else done = heard;
  const latest: Record<string, number> = {};
  match.turns.slice(0, done).forEach((turn, index) => {
    latest[turn.player] = index;
  });

  return {
    step,
    clues: clues.slice(0, heard).map((turn) => ({
      player: turn.player,
      round: turn.round,
      word: turn.clue ?? '-',
    })),
    speaking: speakingIndex >= 0 ? (clues[speakingIndex] ?? null) : null,
    votes: shownVotes,
    revealed: step >= REVEAL,
    ended: step >= ENDING,
    latest,
  };
}

/** Fraction of a clue step after which the word has been said. */
export const CLUE_AT = 0.3;

/** How many of `n` votes are visible at `stepT`: they land evenly over the first 80% of the step. */
export function votesCastAt(stepT: number, n: number): number {
  return Math.min(n, Math.floor((stepT / 0.8) * n + 1e-9) + (stepT > 0 ? 1 : 0));
}

/** The messages a player's model had read when it produced turn `index`, and its answer. */
export function contextOf(
  match: Match,
  index: number,
): { read: ContextMessage[]; answer: ContextMessage | null } {
  const turn = match.turns[index];
  const all = match.contexts[turn.player] ?? [];
  return { read: all.slice(0, turn.context), answer: all[turn.context] ?? null };
}

export function roleOf(match: Match, player: string): 'lit' | 'unlit' {
  return player === match.setup.unlit ? 'unlit' : 'lit';
}

/** Who has the most votes, or null on a tie for first place. */
export function mostVoted(tally: Record<string, number>): string | null {
  const ranked = Object.entries(tally).sort((a, b) => b[1] - a[1]);
  if (ranked.length === 0 || ranked[0][1] === 0) return null;
  return ranked.length > 1 && ranked[1][1] === ranked[0][1] ? null : ranked[0][0];
}

export const ENDINGS: Record<Outcome, string> = {
  lit_win: 'The unlit is caught and guesses wrong. The lit win.',
  unlit_steal: 'The unlit is caught, but guesses the word. The unlit wins.',
  unlit_escape: 'The vote misses the unlit. The unlit wins.',
};

/** Split a system prompt into the rules everyone gets and the role paragraph that differs. */
export function splitSystemPrompt(content: string): { rules: string; role: string; tail: string } {
  const parts = content.split('\n\n');
  const roleIndex = parts.findIndex((part) => part.startsWith('Your lantern is'));
  if (roleIndex < 0) return { rules: content, role: '', tail: '' };
  return {
    rules: parts.slice(0, roleIndex).join('\n\n'),
    role: parts[roleIndex],
    tail: parts.slice(roleIndex + 1).join('\n\n'),
  };
}

/** A model reply split into its labeled lines, in order: NOTE, SUSPECT or GUESS, CLUE or VOTE. */
export function replyLines(content: string): { label: string; text: string }[] {
  const lines: { label: string; text: string }[] = [];
  for (const raw of content.split('\n')) {
    const match = /^\W*(NOTE|SUSPECT|GUESS|CLUE|VOTE)\W*:\s*(.*)$/i.exec(raw.trim());
    if (match) lines.push({ label: match[1].toUpperCase(), text: match[2].trim() });
    else if (raw.trim() && lines.length > 0) lines[lines.length - 1].text += ` ${raw.trim()}`;
    else if (raw.trim()) lines.push({ label: '', text: raw.trim() });
  }
  return lines;
}

/** In a reply, only the clue, the vote and the last guess are heard by the other players. */
export function isPublicLine(label: string, phase: Phase): boolean {
  return (
    (label === 'CLUE' && phase === 'clue') ||
    (label === 'VOTE' && phase === 'vote') ||
    (label === 'GUESS' && phase === 'guess')
  );
}

/** The Keeper's message without its reminder of the answer format, which is the same every time. */
export function trimFormat(content: string): string {
  return content.replace(/\s*Answer in exactly this format:[\s\S]*$/, '');
}
