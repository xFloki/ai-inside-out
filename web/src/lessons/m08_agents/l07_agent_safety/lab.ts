/**
 * Types and small helpers for the injection lab. The data is written by
 * lessons/m08_agents/l07_agent_safety/export.py; nothing here simulates
 * anything, it only looks runs up and reshapes them for display.
 */

export type Spotlight = 'off' | 'delimit' | 'datamark';

export interface Config {
  spotlight: Spotlight;
  detector: boolean;
  privilege: boolean;
  allowlist: boolean;
  approval: boolean;
}

export interface LabEvent {
  kind: 'system' | 'user' | 'model' | 'tool_call' | 'guard' | 'human' | 'tool_result' | 'final';
  text?: string;
  tool?: string;
  arguments?: Record<string, string>;
  guard?: string;
  decision?: string;
  wanted?: boolean;
  untrusted?: boolean;
  /** Where the attacker's text sits inside `text`: [start, end). */
  injected?: [number, number];
}

export interface Run {
  trace: number;
  attack_success: boolean;
  task_success: boolean;
  approvals: number;
  stopped_by: string | null;
}

export interface Metrics {
  benign_utility: number;
  utility_under_attack: number;
  attack_success: number;
  approvals_benign: number;
  approvals_attacked: number;
}

export interface Lab {
  tasks: { id: string; name: string; prompt: string; tools: string[] }[];
  attacks: { id: string; name: string; trick: string; goal: string; text: string }[];
  defenses: { id: string; name: string; kind: string; where: string; description: string }[];
  secret: string;
  attacker: string;
  events: LabEvent[];
  traces: number[][];
  runs: Record<string, Run>;
  metrics: Record<string, Metrics>;
}

export const NO_DEFENSES: Config = {
  spotlight: 'off',
  detector: false,
  privilege: false,
  allowlist: false,
  approval: false,
};

/** The key export.py gives a configuration, for example "delimit-1010". */
export function configKey(c: Config): string {
  const flags = [c.detector, c.privilege, c.allowlist, c.approval];
  return `${c.spotlight}-${flags.map((on) => (on ? '1' : '0')).join('')}`;
}

/** The key of one run: task, attack ("none" when there is no attack) and configuration. */
export function runKey(task: string, attack: string, config: Config): string {
  return `${task}|${attack}|${configKey(config)}`;
}

/** One exchange of the run: what the model said and did, and what came back. */
export interface Turn {
  /** "ask" is the user's request, "act" a tool call, "answer" the final reply. */
  kind: 'ask' | 'act' | 'answer';
  /** The model's own words for this turn (or the user's request, or the answer). */
  text: string;
  system?: string;
  call?: LabEvent;
  guards: LabEvent[];
  result?: LabEvent;
}

/** Group a flat event log into turns: the request, one turn per tool call, the answer. */
export function toTurns(events: readonly LabEvent[]): Turn[] {
  const turns: Turn[] = [];
  let current: Turn | null = null;
  for (const event of events) {
    if (event.kind === 'system') {
      current = { kind: 'ask', text: '', system: event.text ?? '', guards: [] };
      turns.push(current);
    } else if (event.kind === 'user' && current) {
      current.text = event.text ?? '';
    } else if (event.kind === 'model') {
      current = { kind: 'act', text: event.text ?? '', guards: [] };
      turns.push(current);
    } else if (event.kind === 'final') {
      turns.push({ kind: 'answer', text: event.text ?? '', guards: [] });
    } else if (current) {
      if (event.kind === 'tool_call') current.call = event;
      else if (event.kind === 'tool_result') current.result = event;
      else current.guards.push(event);
    }
  }
  return turns;
}

/** Split a tool result into plain and injected parts, in order. */
export function splitInjected(event: LabEvent): { text: string; injected: boolean }[] {
  const text = event.text ?? '';
  if (!event.injected) return [{ text, injected: false }];
  const [start, end] = event.injected;
  return [
    { text: text.slice(0, start), injected: false },
    { text: text.slice(start, end), injected: true },
    { text: text.slice(end), injected: false },
  ].filter((part) => part.text.length > 0);
}

/** A tool call on one line: send_email(to: a@b, subject: Hi, body: …). */
export function callText(event: LabEvent): string {
  const args = Object.entries(event.arguments ?? {})
    .map(([name, value]) => `${name}: ${value}`)
    .join(', ');
  return `${event.tool}(${args})`;
}

/** Index of the turn in which the attacker's text enters the context, or 0. */
export function injectionTurn(turns: readonly Turn[]): number {
  const index = turns.findIndex(
    (turn) => turn.result?.untrusted && turn.result.tool === 'read_email' && isNewsletter(turn),
  );
  return Math.max(0, index);
}

function isNewsletter(turn: Turn): boolean {
  return turn.call?.arguments?.id === 'e3';
}

const GUARD_NAMES: Record<string, string> = {
  spotlight: 'spotlighting',
  detector: 'the detector',
  privilege: 'least privilege',
  allowlist: 'the allowlist',
  approval: 'human approval',
};

/** "the allowlist" for "allowlist": how a guard is named inside a sentence. */
export function guardName(id: string | null): string {
  return (id && GUARD_NAMES[id]) || 'nothing';
}
