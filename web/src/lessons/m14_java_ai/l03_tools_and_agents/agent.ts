/**
 * The exported agent runs (web/public/data/m14_java_ai/l03_tools_and_agents/agent.json, written by
 * Export.java) and the schedule that turns one run into a scene.
 */
export const LESSON = 'm14_java_ai/l03_tools_and_agents';

export interface Call {
  id: string;
  name: string;
  input: Record<string, unknown>;
}
export interface Answered {
  id: string;
  content: string;
  isError: boolean;
}
/** One request to the model: what was new in it, and the reply. */
export interface AgentStep {
  results: Answered[];
  messages: number;
  inputTokens: number;
  calls: Call[];
  text: string | null;
  stopReason: string;
}
export interface Run {
  question: string;
  steps: AgentStep[];
}
export interface Attempt {
  label: string;
  input: Record<string, unknown>;
  content: string;
  isError: boolean;
  stoppedAt: 'record' | 'method' | null;
}
export interface AgentData {
  system: string;
  tools: string[];
  runs: Run[];
  limits: { maxSteps: number; requests: number; answer: string | null }[];
  card: {
    name: string;
    description: string;
    record: string;
    components: { name: string; javaType: string; description: string }[];
    schema: Record<string, unknown>;
    attempts: Attempt[];
  };
}

/** One stop of the scene. `request` counts from 0. */
export interface Stage {
  kind: 'ask' | 'model' | 'tools' | 'answer';
  label: string;
  request: number;
}

/** Ask, then model and tools in turn, then the answer. */
export function stages(run: Run): Stage[] {
  const list: Stage[] = [{ kind: 'ask', label: 'Question', request: 0 }];
  run.steps.forEach((step, request) => {
    list.push({ kind: 'model', label: `Request ${request + 1}`, request });
    list.push(
      step.stopReason === 'tool_use'
        ? { kind: 'tools', label: 'Run tools', request }
        : { kind: 'answer', label: 'Answer', request },
    );
  });
  return list;
}

/** A line of the conversation. `message` numbers the message it belongs to, from 1. */
export interface Line {
  message: number;
  role: 'user' | 'assistant';
  kind: 'text' | 'call' | 'result' | 'error';
  text: string;
  /** Pairs a call with its result. */
  id: string | null;
  /** Index of the stage that adds it. */
  stage: number;
}

export const callText = (call: Call): string =>
  `${call.name}(${Object.values(call.input)
    .map((v) => JSON.stringify(v))
    .join(', ')})`;

/** Every block of every message, in the order the agent adds them. */
export function conversation(run: Run): Line[] {
  const lines: Line[] = [
    { message: 1, role: 'user', kind: 'text', text: run.question, id: null, stage: 0 },
  ];
  run.steps.forEach((step, r) => {
    for (const result of step.results)
      lines.push({
        message: 2 * r + 1,
        role: 'user',
        kind: result.isError ? 'error' : 'result',
        text: result.content,
        id: result.id,
        stage: 2 * r,
      });
    for (const call of step.calls)
      lines.push({
        message: 2 * r + 2,
        role: 'assistant',
        kind: 'call',
        text: callText(call),
        id: call.id,
        stage: 2 * r + 1,
      });
    if (step.text !== null)
      lines.push({
        message: 2 * r + 2,
        role: 'assistant',
        kind: 'text',
        text: step.text,
        id: null,
        stage: 2 * r + 1,
      });
  });
  return lines;
}
