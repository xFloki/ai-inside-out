/** The shape of traces.json, and the guard arithmetic of evaluate.py for the threshold piece. */

export interface Span {
  id: number;
  parent: number | null;
  name: string;
  /** Milliseconds since the request began. */
  start: number;
  end: number;
  attributes: {
    question?: string;
    answer?: string;
    redacted?: string[];
    pages?: string[];
    scores?: number[];
    model?: string;
    input_tokens?: number;
    output_tokens?: number;
    output?: string;
    support?: number;
  };
}

export interface Answer {
  question: string;
  truth: string;
  right: boolean;
  answer: string;
  support: number;
}

export interface Counts {
  wrong_blocked: number;
  wrong_sent: number;
  right_blocked: number;
  right_sent: number;
}

export interface TraceData {
  model: string;
  hardware: string;
  after_fix: string;
  pages: Record<string, string>;
  answers: Answer[];
  tickets: { index: number; spans: Span[] }[];
  checks: (Counts & { threshold: number })[];
}

export function tryThreshold(answers: readonly Answer[], threshold: number): Counts {
  const count = (blocked: boolean, right: boolean) =>
    answers.filter((a) => a.support < threshold === blocked && a.right === right).length;
  return {
    wrong_blocked: count(true, false),
    wrong_sent: count(false, false),
    right_blocked: count(true, true),
    right_sent: count(false, true),
  };
}

export function depth(span: Span, spans: readonly Span[]): number {
  const parent = spans.find((s) => s.id === span.parent);
  return parent ? depth(parent, spans) + 1 : 0;
}

export interface Dot<T> {
  item: T;
  x: number;
  /** 0 for the dot on the line, then 1, 2, … for dots stacked on it. */
  level: number;
}

/** Stacks dots that would overlap: x in pixels, at least `size` apart on each level. */
export function stack<T>(items: readonly T[], x: (item: T) => number, size: number): Dot<T>[] {
  const lastX: number[] = [];
  return [...items]
    .sort((a, b) => x(a) - x(b))
    .map((item) => {
      const at = x(item);
      let level = lastX.findIndex((last) => at - last >= size);
      if (level < 0) level = lastX.length;
      lastX[level] = at;
      return { item, x: at, level };
    });
}
