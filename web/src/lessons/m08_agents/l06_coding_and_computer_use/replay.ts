// Pure helpers for the two replays of this lesson. No DOM, so Vitest checks them on the real data.

export interface TestReport {
  passed: number;
  failed: number;
  failing: string[];
}

export interface ReplayStep {
  index: number;
  /** Which model call this step belongs to, from 1. */
  call: number;
  kind: 'thought' | 'tool_call' | 'tool_result' | 'answer';
  text?: string;
  tool?: string;
  arguments?: Record<string, string>;
  edit?: { path: string; line: number; old: string; new: string };
  tests?: TestReport;
  context_tokens: number;
  /** Index into `versions`: the file as it is after this step. */
  version: number;
}

export interface Replay {
  task: string;
  files: Record<string, string>;
  edited_file: string;
  versions: string[];
  steps: ReplayStep[];
  answer: string;
  summary: { model_calls: number; edits: number; context_tokens: number };
}

/** One model call: what it said, the tool it used, and what came back. */
export interface Turn {
  thought: string;
  tool: string;
  args: Record<string, string>;
  result: string;
  edit: ReplayStep['edit'] | null;
  version: number;
  contextTokens: number;
  /** The most recent test report at the end of this turn, if the tests have run. */
  tests: TestReport | null;
  /** True when this very turn ran the tests. */
  ranTests: boolean;
}

export function toTurns(steps: readonly ReplayStep[]): Turn[] {
  const turns: Turn[] = [];
  let tests: TestReport | null = null;
  for (const step of steps) {
    if (step.call > turns.length) {
      turns.push({
        thought: '',
        tool: '',
        args: {},
        result: '',
        edit: null,
        version: step.version,
        contextTokens: step.context_tokens,
        tests,
        ranTests: false,
      });
    }
    const turn = turns[turns.length - 1];
    turn.version = step.version;
    turn.contextTokens = step.context_tokens;
    if (step.kind === 'thought' || step.kind === 'answer') turn.thought = step.text ?? '';
    if (step.kind === 'tool_call') {
      turn.tool = step.tool ?? '';
      turn.args = step.arguments ?? {};
    }
    if (step.kind === 'tool_result') {
      turn.result = step.text ?? '';
      turn.edit = step.edit ?? null;
      if (step.tests) {
        tests = step.tests;
        turn.tests = tests;
        turn.ranTests = true;
      }
    }
  }
  return turns;
}

/** Names of the tests in a Python test file, in order. */
export function testNames(source: string): string[] {
  return [...source.matchAll(/^def (test_\w+)/gm)].map((m) => m[1]);
}

/** Pytest pads its headings to 80 columns with = and _. Shorten the padding, keep every word. */
export function shortenRules(output: string): string {
  return output.replace(/([=_])\1{3,}/g, '$1$1$1').replace(/ {4,}(?=\[\d+%\])/g, '  ');
}

export interface ScreenState {
  name: string;
  dark_mode: boolean;
  saved: boolean;
  focus: string | null;
}

export interface ScreenStep {
  call: number;
  thought: string;
  action: 'screenshot' | 'left_click' | 'type';
  coordinate?: [number, number];
  text?: string;
  hit?: string | null;
  state: ScreenState;
}

export interface ScreenElement {
  id: string;
  kind: 'text_field' | 'checkbox' | 'label' | 'button';
  label: string;
  rect: [x: number, y: number, w: number, h: number];
}

export interface ScreenRun {
  task: string;
  size: { width: number; height: number };
  elements: ScreenElement[];
  steps: ScreenStep[];
  answer: string;
  summary: { model_calls: number; screenshots: number; clicks: number; missed_clicks: number };
}

/** What the model last saw at step k: the state in the latest screenshot, or null before the first. */
export function lastSeen(steps: readonly ScreenStep[], k: number): ScreenState | null {
  for (let i = Math.min(k, steps.length - 1); i >= 0; i--) {
    if (steps[i].action === 'screenshot') return steps[i].state;
  }
  return null;
}

/** True when the screen has changed, in a way a person would notice, since the last screenshot. */
export function isStale(steps: readonly ScreenStep[], k: number): boolean {
  const seen = lastSeen(steps, k);
  const now = steps[k]?.state;
  if (!now) return false;
  if (!seen) return true;
  return seen.name !== now.name || seen.dark_mode !== now.dark_mode || seen.saved !== now.saved;
}

export function actionText(step: ScreenStep): string {
  if (step.action === 'left_click') return `left_click(${step.coordinate?.join(', ')})`;
  if (step.action === 'type') return `type("${step.text}")`;
  return 'screenshot()';
}
