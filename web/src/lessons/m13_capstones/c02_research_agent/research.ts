/** Types and pure helpers for the pieces of the research agent lesson. */
import type { FlowEdge, FlowMessage, FlowNode } from '@kit';

export const LESSON = 'm13_capstones/c02_research_agent';

export type Status = 'ok' | 'error' | 'repeat' | 'back';

export interface RunStep {
  turn: number;
  tool: string;
  status: Status;
  arguments: Record<string, string>;
  hits?: { id: string; match: string }[];
  result?: string;
}

export interface Note {
  id: string;
  quote: string;
  /** The paragraph around the quote, which is what the writer reads. */
  passage: string;
}

export interface Run {
  id: string;
  question: string;
  /** Documents a person needs to answer; 0 when the archive has no answer. */
  hops: number;
  steps: RunStep[];
  notes: Note[];
  outcome: string;
  answer: string;
  cited: number[];
  correct: boolean;
}

export interface ArchiveDocument {
  title: string;
  kind: string;
  date: string;
  text: string;
}

export interface RunsData {
  llm: string;
  documents: Record<string, ArchiveDocument>;
  runs: Run[];
}

export interface Score {
  correct: boolean;
  answer: string;
  calls: number;
  notes: number;
}

export interface ScoresData {
  llm: string;
  questions: { id: string; question: string; hops: number }[];
  systems: {
    id: string;
    label: string;
    calls: number;
    input_tokens: number;
    results: Record<string, Score>;
  }[];
}

/** Names of the three groups of questions, by the number of documents they need. */
export const GROUPS = [
  { hops: 1, label: 'One document' },
  { hops: 2, label: 'Two documents' },
  { hops: 0, label: 'No answer in the archive' },
] as const;

export const groupOf = (hops: number): string =>
  GROUPS.find((group) => group.hops === hops)?.label ?? '';

/** Seconds per step when a run plays. */
export const STEP_SECONDS = 2.4;

export const NODES: FlowNode[] = [
  { id: 'model', label: 'model', sub: 'picks a tool', kind: 'prob', x: 0, y: 0.5, cx: 0, cy: 0 },
  { id: 'loop', label: 'loop', sub: 'plain code', kind: 'tool', x: 1, y: 0.5, cx: 0, cy: 1 },
  {
    id: 'archive',
    label: 'archive',
    sub: '15 documents',
    kind: 'attention',
    shape: 'store',
    x: 2,
    y: 0,
    cx: 1,
    cy: 0,
  },
  {
    id: 'notebook',
    label: 'notebook',
    sub: 'checks quotes',
    kind: 'attention',
    shape: 'store',
    x: 2,
    y: 1,
    cx: 1,
    cy: 1,
  },
];

export const EDGES: FlowEdge[] = [
  { from: 'model', to: 'loop', curve: 0.18 },
  { from: 'loop', to: 'model', curve: 0.18 },
  { from: 'loop', to: 'archive' },
  { from: 'loop', to: 'notebook' },
];

/** The server that owns a tool, or null when the call never left the loop. */
export function serverOf(step: RunStep): 'archive' | 'notebook' | null {
  if (step.status === 'repeat' || step.tool === 'done') return null;
  return step.tool === 'save_quote' ? 'notebook' : 'archive';
}

/** The scene shows one step per call, then one for the answer. */
export function sceneLabels(run: Run): string[] {
  return [...run.steps.map(verb), 'Answer'];
}

export function verb(step: RunStep): string {
  if (step.status === 'repeat' || step.status === 'error') return 'Refused';
  if (step.tool === 'done') return step.status === 'back' ? 'Not yet' : 'Done';
  return { search_archive: 'Search', read_document: 'Read', save_quote: 'Save' }[step.tool] ?? '?';
}

/** A call travels from the model to the loop to a server; what comes back goes to the model. */
export function messagesOf(run: Run): FlowMessage[] {
  const hop = STEP_SECONDS * 0.26;
  return run.steps.flatMap((step, i): FlowMessage[] => {
    const at = i * STEP_SECONDS;
    const server = serverOf(step);
    const out: FlowMessage[] = [
      { edge: ['model', 'loop'], at, duration: hop, label: verb(step).toLowerCase() },
    ];
    if (server) out.push({ edge: ['loop', server], at: at + hop, duration: hop, kind: 'tool' });
    out.push({
      edge: ['loop', 'model'],
      at: at + hop * 2.4,
      duration: hop,
      kind: step.status === 'ok' ? 'attention' : 'grad',
      label: step.status === 'ok' ? 'result' : 'refused',
    });
    return step.tool === 'done' && step.status === 'ok' ? out.slice(0, 1) : out;
  });
}

/** Position in `run.notes` of the note that a step saved, or -1. */
export function noteSavedBy(run: Run, index: number): number {
  const step = run.steps[index];
  if (!step || step.tool !== 'save_quote' || step.status !== 'ok') return -1;
  const match = step.result?.match(/^Saved as note (\d+)/);
  return match ? Number(match[1]) - 1 : -1;
}

/** How many notes are in the notebook after a step. */
export function notesAfter(run: Run, index: number): number {
  return run.steps.slice(0, index + 1).filter((_, i) => noteSavedBy(run, i) >= 0).length;
}

/** The document a call names, found the way the forgiving server finds it. */
export function documentOf(step: RunStep, ids: string[]): string | null {
  const given = step.arguments.id;
  if (!given) return null;
  if (ids.includes(given)) return given;
  const named = ids.filter((id) => given.split(/[^\w.-]+/).includes(id));
  return named.length === 1 ? named[0] : null;
}

/** Cut a paragraph around the quote it contains, or null when it is not there as one piece. */
export function aroundQuote(note: Note): [string, string, string] | null {
  const at = note.passage.toLowerCase().indexOf(note.quote.toLowerCase());
  if (at < 0) return null;
  const end = at + note.quote.length;
  return [note.passage.slice(0, at), note.passage.slice(at, end), note.passage.slice(end)];
}

export type AnswerPart = { text: string } | { cite: number };

/** Cut an answer into text and citation marks: "At 9:00 [1]." → text, cite 1, text. */
export function splitCitations(answer: string): AnswerPart[] {
  return answer
    .split(/(\[\d+\])/)
    .filter(Boolean)
    .map((part) => {
      const cite = part.match(/^\[(\d+)\]$/);
      return cite ? { cite: Number(cite[1]) } : { text: part };
    });
}

/** Right answers of one system: in each group, and in all. */
export function tally(data: ScoresData, system: string) {
  const results = data.systems.find((s) => s.id === system)!.results;
  const count = (qs: ScoresData['questions']) => ({
    right: qs.filter((q) => results[q.id].correct).length,
    total: qs.length,
  });
  return {
    groups: GROUPS.map((g) => count(data.questions.filter((q) => q.hops === g.hops))),
    all: count(data.questions),
  };
}
