// Pure helpers for the swimlanes: beats, lanes and arrows from one recorded run.

export interface LaneEvent {
  kind: 'model' | 'tool' | 'delegate' | 'return';
  agent: string;
  /** The other end of a delegate or return message. */
  to?: string;
  t_start: number;
  t_end: number;
  text: string;
  input_tokens: number;
  output_tokens: number;
  message_tokens: number;
  /** Tokens in the receiving agent's context once this event is over. */
  context_tokens: number;
}

export interface LaneRun {
  task: string;
  mode: string;
  label: string;
  agents: string[];
  events: LaneEvent[];
  answer: string;
  ok: boolean;
  outcome: string;
  summary: {
    model_calls: number;
    total_tokens: number;
    lead_peak_context: number;
    seconds: number;
  };
}

export interface Runs {
  tasks: Record<string, { title: string; prompt: string }>;
  runs: LaneRun[];
}

/** Everything that starts at one moment of the simulated clock. */
export interface Beat {
  start: number;
  end: number;
  events: LaneEvent[];
}

/** Events of parallel agents that start this close together are one moment to a reader. */
const TOGETHER = 0.15;

const phase = (e: LaneEvent) =>
  e.kind === 'tool' ? 'tool' : e.kind === 'return' ? 'return' : 'model';

/** The run cut into moments: things of one phase that start together, then the end. */
export function toBeats(run: LaneRun): Beat[] {
  const order = { return: 0, tool: 1, model: 2 };
  const events = [...run.events].sort(
    (a, b) => a.t_start - b.t_start || order[phase(a)] - order[phase(b)],
  );
  const groups: LaneEvent[][] = [];
  for (const e of events) {
    const last = groups.at(-1);
    const same =
      last !== undefined && phase(last[0]) === phase(e) && e.t_start - last[0].t_start <= TOGETHER;
    if (same) last.push(e);
    else groups.push([e]);
  }
  const finish = run.summary.seconds;
  const beats = groups.map((group, i) => ({
    // From the last thing to start, so everything in earlier beats is over by then.
    start: group.at(-1)!.t_start,
    end: groups[i + 1]?.at(-1)!.t_start ?? finish,
    events: group,
  }));
  return [...beats, { start: finish, end: finish, events: [] }];
}

/** Simulated time at a position inside a beat, `u` from 0 to 1. */
export const clockAt = (beat: Beat, u: number) => beat.start + (beat.end - beat.start) * u;

/** Tokens in an agent's context at time t: its last finished event, or the message it was sent. */
export function contextAt(run: LaneRun, agent: string, t: number): number {
  let tokens = 0;
  for (const e of run.events) {
    if (e.t_end > t + 1e-9) continue;
    const owner = e.kind === 'delegate' || e.kind === 'return' ? e.to : e.agent;
    if (owner === agent) tokens = Math.max(tokens, e.context_tokens);
  }
  return tokens;
}

/** Tokens processed by all model calls that have finished by time t. */
export function tokensAt(run: LaneRun, t: number): number {
  return run.events
    .filter((e) => e.kind === 'model' && e.t_end <= t + 1e-9)
    .reduce((sum, e) => sum + e.input_tokens + e.output_tokens, 0);
}

/** Tool calls in a model's reply, without the JSON: the arguments that identify the call. */
export function shortCalls(text: string): string {
  return text
    .replace(/read_doc\(\{"model": "([^"]+)", "topic": "([^"]+)"\}\)/g, 'read_doc($1, $2)')
    .replace(/delegate\(\{"name": "([^"]+)".*?\}\)(?=\s|$)/gs, 'delegate($1, brief)')
    .replace(/```(python)?\n?/g, '');
}

/** One line per thing that happens in a beat; identical tool calls of one agent are counted. */
export function describe(
  events: readonly LaneEvent[],
): { who: string; kind: string; text: string }[] {
  const out: { who: string; kind: string; text: string }[] = [];
  const tools = new Map<string, LaneEvent[]>();
  // When briefs go out, they are the news: the helpers' first calls only ask for their pages.
  let first: LaneEvent | null = null;
  const briefs = events.some((e) => e.kind === 'delegate');
  for (const e of events) {
    if (briefs && e.kind === 'model') continue;
    if (e.kind === 'tool') {
      tools.set(e.agent, [...(tools.get(e.agent) ?? []), e]);
    } else if (e.kind === 'model') {
      out.push({ who: e.agent, kind: 'model call', text: shortCalls(e.text) });
    } else if (e.kind === 'delegate') {
      const text = shortCalls(e.text);
      const same = first !== null && e.to && text.replaceAll(e.to, first.to!) === first.text;
      first ??= { ...e, text };
      out.push({
        who: `${e.agent} to ${e.to}`,
        kind: 'brief',
        text: same ? `The same brief, for ${e.to}.` : text,
      });
    } else {
      out.push({ who: `${e.agent} to ${e.to}`, kind: 'summary', text: shortCalls(e.text) });
    }
  }
  for (const [agent, list] of tools) {
    const read = list.reduce((sum, e) => sum + e.message_tokens, 0);
    const pages = list.length === 1 ? '1 page' : `${list.length} pages at once`;
    out.push({ who: agent, kind: 'tool', text: `reads ${pages}: ${read} tokens into its context` });
  }
  return out;
}
