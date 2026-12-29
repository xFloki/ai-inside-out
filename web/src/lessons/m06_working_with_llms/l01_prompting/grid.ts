/** Types of grid.json and label_order.json, and the prompt builder of prompts.py in TypeScript. */
export type PartId = 'role' | 'instruction' | 'definitions' | 'examples' | 'format';
export type Verdict = 'correct' | 'wrong' | 'unusable';
export type Parts = Record<PartId, boolean>;

export interface Row {
  output: string;
  truncated: boolean;
  verdict: Verdict;
  mentioned: string | null;
  first_tokens: { token: string; p: number }[];
}
export interface Variant {
  usable: number;
  correct: number;
  mentions: number;
  prompt_tokens: number;
  rows: Row[];
  prompt: { role: string; content: string }[];
}
export interface Grid {
  model: string;
  max_tokens: number;
  labels: string[];
  parts: { id: PartId; label: string; text: string }[];
  tickets: { text: string; label: string }[];
  examples: { text: string; label: string }[];
  variants: Record<string, Variant>;
}
export interface LabelOrder {
  total: number;
  orders: { order: string[]; answers: Record<string, number>; correct: number }[];
}

/** The order in which the data names the parts of a prompt. */
const KEY_ORDER: PartId[] = ['role', 'instruction', 'definitions', 'examples', 'format'];

export function variantKey(parts: Parts): string {
  return KEY_ORDER.filter((id) => parts[id]).join('+') || 'bare';
}

/** One stretch of the prompt, and the part it comes from. */
export interface PromptBlock {
  part: PartId | 'message';
  role: 'system' | 'user';
  text: string;
}

/** The prompt for one message, block by block. The same rules as `build_messages` in prompts.py. */
export function buildPrompt(grid: Grid, parts: Parts, message: string): PromptBlock[] {
  const text = (id: PartId) => grid.parts.find((p) => p.id === id)!.text;
  const blocks: PromptBlock[] = [];
  if (parts.role) blocks.push({ part: 'role', role: 'system', text: text('role') });
  for (const id of ['instruction', 'definitions', 'format'] as const) {
    if (parts[id]) blocks.push({ part: id, role: 'user', text: text(id) });
  }
  if (parts.examples) {
    for (const ex of grid.examples) {
      blocks.push({
        part: 'examples',
        role: 'user',
        text: `Message: ${ex.text}\nQueue: ${ex.label}`,
      });
    }
  }
  const alone = !blocks.some((b) => b.role === 'user');
  const last = alone ? message : `Message: ${message}${parts.examples ? '\nQueue:' : ''}`;
  blocks.push({ part: 'message', role: 'user', text: last });
  return blocks;
}
