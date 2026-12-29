/** The arithmetic of release.py. lesson.test.ts checks it against the exported table. */

export interface ReleaseTable {
  per_hour: number;
  reaction_hours: number;
  shares: number[];
  table: Record<
    string,
    {
      messages: number;
      releases: { hours_to_first: number; hours_to_be_sure: number; bad_answers: number }[];
    }
  >;
}

/** Messages the new version must handle to be 95% sure of having failed at least once. */
export function messagesToNotice(rate: number, sure = 0.95): number {
  return Math.ceil(Math.log(1 - sure) / Math.log(1 - rate));
}

export function release(share: number, rate: number, perHour: number, reactionHours: number) {
  const seen = share * perHour;
  const needed = messagesToNotice(rate);
  return {
    needed,
    hoursToFirst: 1 / rate / seen,
    hoursToBeSure: needed / seen,
    /** On average, if you switch back at the first failure: that one, and the ones after it. */
    badBefore: 1,
    badWhileReacting: rate * seen * reactionHours,
  };
}
