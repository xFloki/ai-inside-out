/**
 * Logic of the agent trace player, without any DOM: the shape of runs.json, how a recorded
 * run becomes a list of phases, and what is on screen at a given scene time.
 *
 * A run is a task and a list of agent steps. A step that calls a tool has three phases:
 * the model writes (think), your code runs the tool (act), the result is appended (observe).
 * The last step of a finished run has one phase: the model writes its final answer.
 */

export const LESSON = 'm08_agents/l01_agent_loop';

export interface AgentStep {
  thought: string;
  /** Name after "Action:", or null when the model wrote a final answer. */
  action: string | null;
  actionInput: Record<string, unknown> | null;
  /** What the tool returned (or an error message), or null on the final step. */
  observation: string | null;
  finalAnswer: string | null;
  /** The text the model wrote for this step, before any parsing. */
  raw: string;
  /** Tokens the model read to write this step: the whole transcript so far. */
  inputTokens: number;
  outputTokens: number;
}

export type Verdict = 'correct' | 'wrong' | 'gave_up';

export interface Run {
  id: string;
  title: string;
  task: string;
  expected: string;
  answer: string | null;
  outcome: 'answered' | 'step_limit';
  verdict: Verdict;
  note: string;
  seconds: number;
  steps: AgentStep[];
}

export interface RunsFile {
  model: string;
  hardware: string;
  decoding: string;
  systemPrompt: string;
  tools: { name: string; description: string }[];
  files: { path: string; content: string }[];
  runs: Run[];
}

export type PhaseKind = 'task' | 'think' | 'act' | 'observe' | 'answer' | 'limit';

export interface Phase {
  kind: PhaseKind;
  /** Index of the agent step the phase belongs to (0 for the task, the last step for the limit). */
  step: number;
}

export const PHASE_NAMES: Record<PhaseKind, string> = {
  task: 'Task',
  think: 'Think',
  act: 'Act',
  observe: 'Observe',
  answer: 'Answer',
  limit: 'Step limit',
};

export const SHORT_TITLES: Record<string, string> = {
  bells: 'Bells',
  helmet_price: 'Helmet price',
  march_revenue: 'March revenue',
  may_helmets: 'May helmets',
  phone: 'Phone number',
};

export const VERDICT_WORDS: Record<Verdict, string> = {
  correct: 'correct',
  wrong: 'wrong',
  gave_up: 'no answer',
};

/** The run as the scene plays it: the task, then each step's phases, then how it ended. */
export function buildPhases(run: Run): Phase[] {
  const phases: Phase[] = [{ kind: 'task', step: 0 }];
  run.steps.forEach((step, i) => {
    if (step.finalAnswer !== null) {
      phases.push({ kind: 'answer', step: i });
    } else {
      phases.push(
        { kind: 'think', step: i },
        { kind: 'act', step: i },
        { kind: 'observe', step: i },
      );
    }
  });
  if (run.outcome === 'step_limit') phases.push({ kind: 'limit', step: run.steps.length - 1 });
  return phases;
}

export interface SceneState {
  /** Index of the newest phase on screen; `count` when the run is over and the verdict shows. */
  shown: number;
  /** How far the newest phase has come in, 0..1. It lands a little before its slot ends. */
  progress: number;
  done: boolean;
}

/**
 * What is on screen at scene time `t`. Phase 0 (the task) is there from the start, phase k
 * comes in during the k-th slot, and the last slot brings the verdict.
 */
export function sceneAt(t: number, seconds: number, count: number): SceneState {
  const shown = Math.min(count, Math.max(0, Math.ceil(t / seconds - 1e-9)));
  const progress =
    shown === 0 ? 1 : Math.min(1, Math.max(0, ((t - (shown - 1) * seconds) / seconds) * 1.4));
  return { shown, progress, done: shown >= count };
}

/** How much of a phase has happened, 0..1, given the scene state. */
export function phaseProgress(index: number, state: SceneState): number {
  if (index < state.shown) return 1;
  return index === state.shown ? state.progress : 0;
}

export interface StepView {
  /** How much of the model's text is written, 0..1. */
  wrote: number;
  /** How far the action has traveled to your code, 0..1 (also 1 for a final answer). */
  acted: number;
  /** How far the observation has come back, 0..1. */
  observed: number;
}

/** The state of one agent step: which of its three phases have happened. */
export function stepView(phases: readonly Phase[], step: number, state: SceneState): StepView {
  const view: StepView = { wrote: 0, acted: 0, observed: 0 };
  phases.forEach((phase, i) => {
    if (phase.step !== step) return;
    const p = phaseProgress(i, state);
    if (phase.kind === 'think') view.wrote = p;
    else if (phase.kind === 'act') view.acted = p;
    else if (phase.kind === 'observe') view.observed = p;
    else if (phase.kind === 'answer') view.wrote = p;
  });
  return view;
}

/** "read_file({"path": "notes.md"})": an action as a call. */
export function formatAction(step: AgentStep): string {
  if (step.action === null) return '';
  return `${step.action}(${JSON.stringify(step.actionInput ?? {})
    .replaceAll('":', '": ')
    .replaceAll(',"', ', "')})`;
}

/** Newlines as visible marks, so a file fits on one or two lines of a card. */
export function oneLine(text: string): string {
  return text.replaceAll('\n', ' ↵ ');
}

export const isError = (step: AgentStep): boolean =>
  step.observation?.startsWith('Error:') ?? false;

const MARKER_WORDS = ['Thought:', 'Action Input:', 'Action:', 'Final Answer:'];
const MARKERS = /(Thought:|Action Input:|Action:|Final Answer:)/;

export interface RawPart {
  text: string;
  /** One of the four words the parser looks for. */
  marker: boolean;
}

/** The first `fraction` of the model's text, cut into the parser's markers and the rest. */
export function rawParts(raw: string, fraction = 1): RawPart[] {
  const visible = raw.slice(0, Math.round(raw.length * Math.min(1, Math.max(0, fraction))));
  return visible
    .split(MARKERS)
    .filter((text) => text !== '')
    .map((text) => ({ text, marker: MARKER_WORDS.includes(text) }));
}

/** Tokens read by all model calls up to and including step `upTo`: what the run has cost so far. */
export function tokensReadSoFar(run: Run, upTo: number): number {
  return run.steps.slice(0, upTo + 1).reduce((sum, step) => sum + step.inputTokens, 0);
}

/** Steps whose action and input repeat the step before: the agent going in circles. */
export function repeats(run: Run): number[] {
  const out: number[] = [];
  for (let i = 1; i < run.steps.length; i++) {
    const a = run.steps[i - 1];
    const b = run.steps[i];
    if (b.action !== null && formatAction(a) === formatAction(b)) out.push(i);
  }
  return out;
}

/** One sentence for the phase the scene is at. */
export function captionFor(run: Run, phases: readonly Phase[], index: number): string {
  const phase = phases[index];
  const step = run.steps[phase.step];
  const n = phase.step + 1;
  const next = run.steps[phase.step + 1];
  switch (phase.kind) {
    case 'task':
      return 'The task is the first message. The model has seen no file yet: everything it will know has to arrive through an observation.';
    case 'think':
      return `Step ${n}, think: the model reads the whole transcript (${step.inputTokens} tokens) and writes a thought and an action. So far it is only text.`;
    case 'act':
      if (step.observation?.startsWith('Error: there is no tool'))
        return `Step ${n}, act: your code finds “Action: ${step.action}”, but no tool has that name, so nothing runs. The error message becomes the observation.`;
      return `Step ${n}, act: your code finds “Action: ${step.action}” in that text and runs the tool. The model does nothing while this happens.`;
    case 'observe':
      return next
        ? `Step ${n}, observe: the result is appended to the transcript. The next step reads all of it again: ${next.inputTokens} tokens instead of ${step.inputTokens}.`
        : `Step ${n}, observe: the result is appended to the transcript, but there is no next step to read it.`;
    case 'answer':
      return `Step ${n}: the model writes “Final Answer:” instead of an action. Your code sees that and leaves the loop.`;
    case 'limit':
      return `${run.steps.length} steps and no final answer. The step limit, not the model, ends this run.`;
  }
}
