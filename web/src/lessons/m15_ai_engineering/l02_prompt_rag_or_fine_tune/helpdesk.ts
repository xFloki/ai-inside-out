// Types and helpers for helpdesk.json, written by
// lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/export.py.

export const LESSON = 'm15_ai_engineering/l02_prompt_rag_or_fine_tune';

export type MethodId = 'prompt' | 'whole_page' | 'rag' | 'fine_tune' | 'fine_tune_rag';
/** A method as recorded: the careful fine-tune is a second set of LoRA weights. */
export type VariantId = MethodId | 'careful_fine_tune' | 'careful_fine_tune_rag';
export type Wording = 'question' | 'paraphrase';

export interface Score {
  n: number;
  right: number;
  wrong: number;
  format: number;
  found: number;
}

export interface MethodSummary {
  id: VariantId;
  label: string;
  question: Score;
  paraphrase: Score;
  prompt_tokens: number;
  seconds: number;
  changed?: { n: number; new: number; old: number };
}

export interface Fact {
  id: string;
  text: string;
  question: string;
  paraphrase: string;
  topic: string;
  changed: string | null;
}

export interface Reply {
  fact: string;
  wording: Wording;
  retrieved: string[];
  output: string;
  right: boolean;
  wrong: boolean;
  format: boolean;
  prompt_tokens: number;
}

export interface Training {
  seconds: number;
  trainable: number;
  examples: number;
  steps: number;
  losses: number[];
  rank: number;
  epochs: number;
  lr: number;
}

export interface HelpDesk {
  summary: {
    model: string;
    embedder: string;
    facts: number;
    changes: number;
    methods: MethodSummary[];
    training: Training;
    careful_training: Training;
    general: {
      n: number;
      base: number;
      fine_tuned: number;
      careful: number;
      shop_format: number;
      careful_shop_format: number;
    };
  };
  systems: { long: string; short: string };
  facts: Fact[];
  replies: Record<VariantId, Reply[]>;
  changed_replies: Partial<Record<VariantId, Reply[]>>;
}

/** The recorded reply for one method, fact and wording, before or after the shop's change. */
export function findReply(
  data: HelpDesk,
  method: VariantId,
  fact: string,
  wording: Wording,
  changed: boolean,
): Reply | undefined {
  const rows = changed ? data.changed_replies[method] : data.replies[method];
  return rows?.find((r) => r.fact === fact && r.wording === wording);
}

/** The recorded variant for a method and a fine-tune recipe. */
export function variantOf(method: MethodId, careful: boolean): VariantId {
  if (careful && method === 'fine_tune') return 'careful_fine_tune';
  if (careful && method === 'fine_tune_rag') return 'careful_fine_tune_rag';
  return method;
}

/** What a reply amounts to, in the words the piece shows. */
export function verdictOf(reply: Reply): 'right' | 'wrong' | 'declined' {
  if (reply.right) return 'right';
  return reply.wrong ? 'wrong' : 'declined';
}

/** The reply text inside the house format, or the raw output when it is not valid JSON. */
export function replyText(reply: Reply): string {
  if (!reply.format) return reply.output;
  try {
    return String(JSON.parse(reply.output).reply);
  } catch {
    return reply.output;
  }
}
