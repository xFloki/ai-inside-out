// Pure helpers for the pattern gallery: turn one recorded run into the beats a scene plays,
// and into the flow diagram that the run actually used. No DOM, so Vitest can check them
// against the exported data.

import type { ColorKind, FlowEdge, FlowMessage, FlowNode } from '@kit';

export interface PatternNode {
  id: string;
  label: string;
  kind: 'input' | 'llm' | 'code' | 'output';
  col: number;
  row: number;
}

export interface PatternStep {
  node: string;
  kind: 'llm' | 'code';
  prompt: string;
  reply: string;
  note: string;
  input_tokens: number;
  output_tokens: number;
  t_start: number;
  t_end: number;
  /** Steps that ran at the same time share a group number. */
  group?: number | null;
}

export interface PatternRun {
  id: string;
  label: string;
  input: string;
  steps: PatternStep[];
  result: string;
  outcome: string;
  /** Where the run ends: the output, or "stop" when a gate or a round cap ended it. */
  end: 'out' | 'stop';
  summary: { calls: number; tokens: number; seconds: number };
}

export interface Pattern {
  id: string;
  title: string;
  decided_by: string;
  when_to_use: string;
  nodes: PatternNode[];
  edges: { from: string; to: string; label: string }[];
  runs: PatternRun[];
}

export interface Gallery {
  clock: { base_seconds: number; seconds_per_token: number };
  patterns: Pattern[];
}

/** One moment of the replay: the steps that run together, or the arrival at the end. */
export interface Beat {
  /** Nodes lit during this beat. */
  nodes: string[];
  /** The recorded steps of this beat. Empty for the first beat (the input) and the last (the end). */
  steps: PatternStep[];
  /** Simulated clock when the beat ends. */
  clock: number;
  /** Model calls and tokens used up to and including this beat. */
  calls: number;
  tokens: number;
}

const KIND: Record<PatternNode['kind'], ColorKind> = {
  input: 'neutral',
  llm: 'token',
  code: 'neutral',
  output: 'prob',
};

/** Input, then the steps (simultaneous ones together), then the end. */
export function toBeats(run: PatternRun): Beat[] {
  const beats: Beat[] = [{ nodes: ['in'], steps: [], clock: 0, calls: 0, tokens: 0 }];
  let calls = 0;
  let tokens = 0;
  for (const step of run.steps) {
    const last = beats[beats.length - 1];
    const together =
      step.group != null &&
      last.steps.length > 0 &&
      last.steps[0].group === step.group &&
      last.steps[0].t_start === step.t_start;
    if (step.kind === 'llm') calls += 1;
    tokens += step.input_tokens + step.output_tokens;
    if (together) {
      last.nodes.push(step.node);
      last.steps.push(step);
      last.clock = Math.max(last.clock, step.t_end);
      last.calls = calls;
      last.tokens = tokens;
    } else {
      beats.push({ nodes: [step.node], steps: [step], clock: step.t_end, calls, tokens });
    }
  }
  const end = beats[beats.length - 1];
  beats.push({ nodes: [run.end], steps: [], clock: end.clock, calls, tokens });
  return beats;
}

/** Names that fit a phone, where five boxes can share a row. */
export const SHORT_LABEL: Record<string, string> = {
  Orchestrator: 'Plan',
  'Read plan': 'Read',
  Synthesize: 'Merge',
  Request: 'In',
  Document: 'Out',
  Performance: 'Speed',
  Correctness: 'Bugs',
  Function: 'Code',
  Technical: 'Tech',
  Decision: 'Verdict',
  // On a phone there is no room for a label on the arrow, so the box says why the run ends there.
  Stop: 'Failed',
  'Last draft': 'Cap hit',
};

/** The nodes of the diagram for one run: workers the orchestrator did not ask for are left out. */
export function diagramNodes(pattern: Pattern, run: PatternRun, narrow = false): FlowNode[] {
  const used = new Set(run.steps.map((s) => s.node));
  const rows = pattern.nodes.filter((n) => !n.id.startsWith('worker_') || used.has(n.id));
  // Center the workers that are left around the row of the orchestrator.
  const workers = rows.filter((n) => n.id.startsWith('worker_'));
  const all = pattern.nodes.filter((n) => n.id.startsWith('worker_'));
  const shift = (all.length - workers.length) / 2;
  return rows.map((n) => ({
    id: n.id,
    label: narrow ? (SHORT_LABEL[n.label] ?? n.label) : n.label,
    // Ending at a gate or a round cap is not an output, so it does not wear the output color.
    kind: n.id === 'stop' ? ('neutral' as const) : KIND[n.kind],
    sub: narrow
      ? undefined
      : n.kind === 'llm'
        ? 'model call'
        : n.kind === 'code'
          ? 'code'
          : undefined,
    shape: n.kind === 'input' || n.kind === 'output' ? 'pill' : 'box',
    x: n.col,
    y: n.id.startsWith('worker_') ? n.row + shift : n.row,
  }));
}

export function diagramEdges(
  pattern: Pattern,
  nodes: readonly FlowNode[],
  narrow = false,
): FlowEdge[] {
  const ids = new Set(nodes.map((n) => n.id));
  return pattern.edges
    .filter((e) => ids.has(e.from) && ids.has(e.to))
    .map((e) => {
      const back = e.label === 'revise';
      // Fan out and fan in along the direction of reading, never over the top of a box.
      const forward = e.to !== 'stop' && !back;
      return {
        from: e.from,
        to: e.to,
        label: (narrow && e.to === 'stop' ? '' : e.label) || undefined,
        dashed: e.to === 'stop' || back,
        ...(forward ? { fromSide: 'right' as const, toSide: 'left' as const } : {}),
        ...(back ? { curve: -0.22, fromSide: 'top' as const, toSide: 'top' as const } : {}),
      };
    });
}

/**
 * One message per edge that the run travels, timed so it arrives as its beat starts.
 * `beatSeconds` is the length of a beat on the scene's timeline.
 */
export function toMessages(
  beats: readonly Beat[],
  edges: readonly FlowEdge[],
  beatSeconds: number,
): FlowMessage[] {
  const out: FlowMessage[] = [];
  for (let i = 1; i < beats.length; i++) {
    for (const from of beats[i - 1].nodes) {
      for (const to of beats[i].nodes) {
        const index = edges.findIndex((e) => e.from === from && e.to === to);
        if (index >= 0)
          out.push({ edge: index, at: (i - 0.45) * beatSeconds, duration: 0.45 * beatSeconds });
      }
    }
  }
  return out;
}

/** Nodes that finished before beat `k` and are not running in it. */
export function doneBefore(beats: readonly Beat[], k: number): string[] {
  const now = new Set(beats[k]?.nodes ?? []);
  const done = new Set<string>();
  for (let i = 0; i < k; i++) for (const id of beats[i].nodes) if (!now.has(id)) done.add(id);
  return [...done];
}

/** Round number of a step in a loop: how many times its node has run so far. */
export function visit(run: PatternRun, step: PatternStep): number {
  let n = 0;
  for (const s of run.steps) {
    if (s.node === step.node) n += 1;
    if (s === step) break;
  }
  return n;
}
