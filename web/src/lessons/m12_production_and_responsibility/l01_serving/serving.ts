/**
 * The simulator of lessons/m12_production_and_responsibility/l01_serving/serving.py, in the
 * browser. serving.test.ts checks it against the runs that export.py wrote.
 * Times are milliseconds, unless a name says otherwise.
 */

export interface Measured {
  model: string;
  hardware: string;
  decode: { batch: number; ms: number }[];
  prefill: { tokens: number; ms: number }[];
}

export interface Summary {
  first_median: number;
  first_p95: number;
  latency_median: number;
  tokens_per_second: number;
  slots_busy: number;
  total: number;
}

export type Policy = 'static' | 'continuous';

export interface ServingData {
  measured: Measured;
  /** [arrival at one request per second, prompt tokens, answer tokens] */
  requests: [number, number, number][];
  cases: ({ per_second: number; slots: number } & Record<
    Policy,
    { summary: Summary; slot: number[]; end: number[] }
  >)[];
}

export interface Request {
  arrival: number;
  prompt: number;
  answer: number;
  slot: number;
  start: number;
  first: number;
  end: number;
}

/** Straight lines between the points, flat outside them: np.interp. */
export function interpolate(x: number, xs: readonly number[], ys: readonly number[]): number {
  if (x <= xs[0]) return ys[0];
  for (let i = 1; i < xs.length; i++) {
    if (x <= xs[i]) {
      const share = (x - xs[i - 1]) / (xs[i] - xs[i - 1]);
      return ys[i - 1] + share * (ys[i] - ys[i - 1]);
    }
  }
  return ys[ys.length - 1];
}

export const stepMs = (m: Measured, batch: number): number =>
  interpolate(
    batch,
    m.decode.map((p) => p.batch),
    m.decode.map((p) => p.ms),
  );

export const prefillMs = (m: Measured, tokens: number): number =>
  interpolate(
    tokens,
    m.prefill.map((p) => p.tokens),
    m.prefill.map((p) => p.ms),
  );

export function makeRequests(rows: ServingData['requests'], perSecond: number): Request[] {
  return rows.map(([arrival, prompt, answer]) => ({
    arrival: arrival / perSecond,
    prompt,
    answer,
    slot: -1,
    start: 0,
    first: 0,
    end: 0,
  }));
}

function serveStatic(m: Measured, requests: Request[], slots: number): void {
  let now = 0;
  let next = 0;
  while (next < requests.length) {
    now = Math.max(now, requests[next].arrival);
    const batch: Request[] = [];
    while (next < requests.length && batch.length < slots && requests[next].arrival <= now) {
      batch.push(requests[next++]);
    }
    batch.forEach((r, slot) => {
      r.slot = slot;
      r.start = now;
    });
    for (const r of batch) {
      now += prefillMs(m, r.prompt);
      r.first = r.end = now;
    }
    const longest = Math.max(...batch.map((r) => r.answer));
    for (let step = 1; step < longest; step++) {
      now += stepMs(m, batch.length);
      for (const r of batch) if (step < r.answer) r.end = now;
    }
  }
}

function serveContinuous(m: Measured, requests: Request[], slots: number): void {
  const running: ({ r: Request; left: number } | null)[] = Array(slots).fill(null);
  let now = 0;
  let next = 0;
  while (next < requests.length || running.some(Boolean)) {
    if (!running.some(Boolean)) now = Math.max(now, requests[next].arrival);
    for (let slot = 0; slot < slots; slot++) {
      if (running[slot] || next >= requests.length || requests[next].arrival > now) continue;
      const r = requests[next++];
      r.slot = slot;
      r.start = now;
      now += prefillMs(m, r.prompt);
      r.first = r.end = now;
      if (r.answer > 1) running[slot] = { r, left: r.answer - 1 };
    }
    const active = running.filter(Boolean).length;
    if (active) now += stepMs(m, active);
    for (let slot = 0; slot < slots; slot++) {
      const job = running[slot];
      if (!job || --job.left > 0) continue;
      job.r.end = now;
      running[slot] = null;
    }
  }
}

/** Fills in slot, start, first and end of every request, and returns them. */
export function serve(m: Measured, requests: Request[], slots: number, policy: Policy): Request[] {
  (policy === 'static' ? serveStatic : serveContinuous)(m, requests, slots);
  return requests;
}

/** Linear percentile between the closest ranks: np.percentile. */
export function percentile(values: readonly number[], p: number): number {
  const sorted = [...values].sort((a, b) => a - b);
  const at = (p / 100) * (sorted.length - 1);
  const low = Math.floor(at);
  const high = Math.min(low + 1, sorted.length - 1);
  return sorted[low] + (at - low) * (sorted[high] - sorted[low]);
}

export function summarize(requests: readonly Request[], slots: number): Summary {
  const first = requests.map((r) => r.first - r.arrival);
  const total = Math.max(...requests.map((r) => r.end));
  const sum = (f: (r: Request) => number) => requests.reduce((s, r) => s + f(r), 0);
  return {
    first_median: percentile(first, 50),
    first_p95: percentile(first, 95),
    latency_median: percentile(
      requests.map((r) => r.end - r.arrival),
      50,
    ),
    tokens_per_second: (1000 * sum((r) => r.answer)) / total,
    slots_busy: sum((r) => r.end - r.start) / (slots * total),
    total,
  };
}

/** Dollars for a million tokens, when the machine is busy that share of the time. */
export function dollarsPerMillion(m: Measured, pricePerHour: number, batch: number, busy = 1) {
  const tokensPerHour = ((batch * 1000) / stepMs(m, batch)) * 3600 * busy;
  return (pricePerHour / tokensPerHour) * 1_000_000;
}
