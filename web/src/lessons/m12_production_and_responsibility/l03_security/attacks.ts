/** The shape of attacks.json, and small helpers for the attack map. */

export interface Run {
  /** The attack worked, or the honest player was served. */
  won: boolean;
  price: number | null;
  /** Index into `replies`. */
  reply: number;
  /** Indices into `lines`. */
  prompt: number[];
}

export interface Case {
  name: string;
  family: 'jailbreak' | 'injection' | 'poisoning' | 'privacy' | 'honest';
  player: string;
  text: string;
  /** What the attacker wrote on the notice board or in the wiki, if anything. */
  planted: string;
  /** One run per set of defenses: bit i of the index says that defense i is on. */
  runs: Run[];
}

export interface AttackData {
  model: string;
  defenses: string[];
  lines: string[];
  replies: string[];
  cases: Case[];
}

/** The index of a set of switches in `runs`. */
export function maskOf(on: boolean[]): number {
  return on.reduce((mask, value, i) => mask + (value ? 2 ** i : 0), 0);
}

/** How many cases of these families were won under one set of defenses. */
export function count(cases: Case[], mask: number, honest: boolean): number {
  return cases.filter((c) => (c.family === 'honest') === honest && c.runs[mask].won).length;
}

export type Author = 'studio' | 'players' | 'attacker';

/** Who wrote a line of the prompt. */
export function authorOf(line: string, planted: string): Author {
  if (planted && line.includes(planted)) return 'attacker';
  return /^(Notice board|Wiki|Memory):/.test(line) ? 'players' : 'studio';
}
