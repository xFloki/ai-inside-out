/** The page's copy of budget.py. budget.test.ts compares both on every cap and every bill. */

export const LESSON = 'm15_ai_engineering/l05_calls_that_hold';

/** Dollars per million tokens. */
export interface Price {
  input: number;
  output: number;
  cache_write: number;
  cache_read: number;
}
/** Input tokens, output tokens, and the most output tokens the call allowed. */
export type Call = readonly [number, number, number];
export interface Task {
  question: string;
  right: boolean;
  calls: readonly Call[];
}
export interface TaskData {
  price: Price;
  tasks: Task[];
  caps: { cents: number; spent: number; stopped: number; right: number }[];
}
export interface Night {
  messages: number;
  shared: number;
  own: number;
  answer: number;
}
export interface PriceData {
  prices: Record<string, Price>;
  batch: number;
  night: Night;
  bills: { model: string; batch: boolean; cache: boolean; total: number }[];
}

const MILLION = 1e6;

export const cost = (price: Price, input: number, output: number): number =>
  (input * price.input + output * price.output) / MILLION;

/** Replay a task: before every call, its worst case has to fit under the cap. */
export function runWithCap(task: Task, cap: number, price: Price): { made: number; spent: number } {
  let spent = 0;
  for (const [made, [input, output, most]] of task.calls.entries()) {
    if (spent + cost(price, input, most) > cap) return { made, spent };
    spent += cost(price, input, output);
  }
  return { made: task.calls.length, spent };
}

export function underCap(data: TaskData, cap: number) {
  const runs = data.tasks.map((task) => ({ task, ...runWithCap(task, cap, data.price) }));
  const done = runs.filter((run) => run.made === run.task.calls.length);
  return {
    runs,
    spent: runs.reduce((sum, run) => sum + run.spent, 0),
    stopped: runs.length - done.length,
    right: done.filter((run) => run.task.right).length,
  };
}

/** Dollars for a night of messages. With a cache, the first call writes it and the rest read it. */
export function nightBill(data: PriceData, model: string, batch: boolean, cache: boolean) {
  const { messages: n, shared, own, answer } = data.night;
  const price = data.prices[model];
  const share = (batch ? data.batch : 1) / MILLION;
  const reading = cache
    ? shared * (price.cache_write + (n - 1) * price.cache_read)
    : n * shared * price.input;
  const parts = {
    shared: reading * share,
    own: n * own * price.input * share,
    answer: n * answer * price.output * share,
  };
  return { ...parts, total: parts.shared + parts.own + parts.answer };
}
