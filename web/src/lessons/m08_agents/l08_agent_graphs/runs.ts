// Pure helpers for the graph runner. No DOM, so Vitest checks them on the real data.
import type { FlowEdge, FlowMessage, FlowNode } from '@kit';

export interface Frame {
  event: 'start' | 'step' | 'answer' | 'crash' | 'restart';
  /** Number of the checkpoint this frame shows. */
  step: number;
  /** The nodes that ran and led here. In a crash: the node that failed. */
  ran: string[];
  /** The nodes that run next. */
  due: string[];
  state: Record<string, string>;
  changed: string[];
  model_calls: number;
  refunds: number;
}

export interface GraphData {
  tickets: Record<string, string>;
  edges: { from: string; to: string; label: string }[];
  model_nodes: string[];
  max_drafts: number;
  runs: Record<string, Frame[]>;
}

export interface Choice {
  ticket: 'lamp' | 'chair' | 'no_order';
  answer: 'yes' | 'no';
  crash: boolean;
  after: 'resume' | 'restart';
  key: boolean;
}

/** The name in runs.json of the run that these controls describe. */
export function runName(c: Choice): string {
  if (c.ticket === 'chair') return `chair-${c.answer}`;
  if (c.ticket === 'lamp' && c.crash) return `crash-${c.after}-${c.key ? 'key' : 'nokey'}`;
  return c.ticket;
}

type Place = [label: string, sub: string, x: number, y: number, cx: number, cy: number];

/** Where each node is drawn: on a wide screen, and on a phone. */
const PLACES: Record<string, Place> = {
  read: ['Read', 'model', 0, 1, 1, 0],
  lookup: ['Look up', 'tool', 1, 1, 1, 1],
  ask: ['Ask', 'model', 1, 2, 0, 1],
  policy: ['Policy', 'code', 2, 0, 0.5, 2],
  history: ['History', 'tool', 2, 2, 1.5, 2],
  decide: ['Decide', 'code', 3, 1, 1, 3],
  approve: ['Approve', 'person', 4, 2, 0, 4],
  refund: ['Refund', 'tool', 5, 1, 1, 4],
  write: ['Write', 'model', 6, 1, 1, 5],
  check: ['Check', 'code', 7, 1, 1, 6],
  END: ['End', '', 8, 1, 1, 7],
};
const KIND = { model: 'token', tool: 'tool', code: 'neutral', person: 'neutral' } as const;

export function toNodes(): FlowNode[] {
  return Object.entries(PLACES).map(([id, [label, sub, x, y, cx, cy]]) => ({
    id,
    label,
    sub: sub || undefined,
    kind: KIND[sub as keyof typeof KIND] ?? 'neutral',
    shape: id === 'END' ? 'pill' : 'box',
    x,
    y,
    cx,
    cy,
  }));
}

/** The arrows of the graph. The one from "ask" to the end is left out: the run just stops there. */
export function toEdges(data: GraphData, narrow: boolean): FlowEdge[] {
  return data.edges
    .filter((e) => e.from !== 'ask')
    .map((e) => {
      const back = e.from === 'check' && e.to === 'write';
      const side = narrow ? ('right' as const) : ('top' as const);
      return {
        from: e.from,
        to: e.to,
        label: e.label || undefined,
        ...(back
          ? { ...(narrow ? {} : { curve: -0.5 }), fromSide: side, toSide: side, dashed: true }
          : {}),
        // On a wide screen, "yes" and "no" leave the person by different sides.
        ...(!narrow && e.from === 'approve'
          ? {
              fromSide: e.to === 'refund' ? ('right' as const) : ('bottom' as const),
              toSide: 'bottom' as const,
            }
          : {}),
      };
    });
}

/** Which checkpoint a frame follows from, when nodes ran in between. */
const previousNodes = (frames: readonly Frame[], i: number): string[] => {
  for (let j = i - 1; j >= 0; j--) if (frames[j].event === 'step') return frames[j].ran;
  return [];
};

/**
 * What travels along the arrows. Frame i arrives during the scene's interval (i - 1, i), so the
 * messages leave at its start and are there after 45% of it.
 */
export function toMessages(
  frames: readonly Frame[],
  edges: readonly FlowEdge[],
  beat: number,
): FlowMessage[] {
  const out: FlowMessage[] = [];
  frames.forEach((frame, i) => {
    if (i === 0 || (frame.event !== 'step' && frame.event !== 'crash')) return;
    for (const from of previousNodes(frames, i)) {
      for (const to of frame.ran) {
        if (edges.some((e) => e.from === from && e.to === to))
          out.push({ edge: [from, to], at: (i - 1) * beat, duration: beat * 0.45 });
      }
    }
  });
  return out;
}

/** Nodes that have finished by frame i, not counting work forgotten by a restart. */
export function finishedBy(frames: readonly Frame[], i: number): string[] {
  const out = new Set<string>();
  for (const frame of frames.slice(0, i + 1)) {
    if (frame.event === 'restart') out.clear();
    if (frame.event === 'step') for (const node of frame.ran) out.add(node);
  }
  return [...out];
}

/** Rows of the state panel, in the order the graph fills them. */
export const KEYS = [
  'order',
  'details',
  'notes',
  'decision',
  'answer',
  'receipt',
  'drafts',
  'problem',
  'draft',
];
