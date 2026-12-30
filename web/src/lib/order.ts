/**
 * The way through the course from one lesson to the next. Optional lessons ("Nice to know") sit
 * last in their module and are a side trip: "Next" passes them by, and the last main lesson of
 * the module offers them apart.
 */
export interface Ordered {
  module: string;
  optional: boolean;
}

export interface Around<T> {
  prev?: T;
  next?: T;
  /** On the last main lesson of a module: its optional lessons. */
  extras: T[];
}

/** `lessons` in course order. */
export function around<T extends Ordered>(lessons: T[], at: number): Around<T> {
  const here = lessons[at];
  if (!here) return { extras: [] };
  const before = lessons.slice(0, at).reverse();
  const after = lessons.slice(at + 1);
  const inReach = (other: T) => !other.optional || (here.optional && other.module === here.module);
  const last = !here.optional && !after.some((l) => l.module === here.module && !l.optional);
  return {
    prev: before.find(inReach),
    next: after.find(inReach),
    extras: last ? lessons.filter((l) => l.module === here.module && l.optional) : [],
  };
}
