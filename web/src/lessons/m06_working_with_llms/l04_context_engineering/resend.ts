/**
 * How much text a chat sends when every call carries the whole conversation.
 * Call k sends the fixed part (system prompt, tools) plus the k - 1 rounds before it.
 */
export interface Resend {
  /** Prompt tokens of each call, in order. */
  prompts: number[];
  /** Everything sent, over all calls. */
  sent: number;
  /** Everything written once: the fixed part and the rounds that were sent. */
  written: number;
}

export function resend(calls: number, fixed: number, perRound: number): Resend {
  const prompts = Array.from({ length: calls }, (_, k) => fixed + k * perRound);
  return {
    prompts,
    sent: prompts.reduce((a, b) => a + b, 0),
    written: prompts[prompts.length - 1] ?? 0,
  };
}
