import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  PROGRESS_EVENT,
  PROGRESS_KEY,
  TEST_PASS_SHARE,
  isDone,
  lessonCount,
  lessonState,
  markDone,
  onProgress,
  parseProgress,
  lessonKey,
  lessonProgress,
  readProgress,
  recordVisit,
  resetProgress,
  saveTestResult,
  testPassed,
  type LessonProgress,
} from './progress';
import { allLessons } from '../../data/curriculum';

const EMPTY = { v: 1, lessons: {}, tests: {} };
const AT = '2026-12-29T10:00:00.000Z';

describe('parseProgress', () => {
  it('returns an empty record for nothing, for text that is not JSON and for the wrong shape', () => {
    for (const raw of [
      null,
      undefined,
      '',
      'not json',
      '{"v":1,',
      'null',
      '42',
      '"text"',
      '[]',
      '[{"v":1}]',
      '{}',
      '{"v":2,"lessons":{"a/b":{"done":{}}}}',
      '{"v":"1"}',
    ]) {
      expect(parseProgress(raw), String(raw)).toEqual(EMPTY);
    }
  });

  it('keeps a well-formed record as it is', () => {
    const data = {
      v: 1,
      lessons: { 'm01_x/y': { seen: AT, ids: ['a', 'b'], done: { a: AT } } },
      tests: { m01_x: { best: 2, total: 3, at: AT } },
    };
    expect(parseProgress(JSON.stringify(data))).toEqual(data);
  });

  it('drops the bad parts and keeps the rest', () => {
    const parsed = parseProgress(
      JSON.stringify({
        v: 1,
        extra: true,
        lessons: {
          good: { seen: AT, ids: ['a', 7, null, 'b'], done: { a: AT, b: 5, c: null } },
          'not-an-object': 'x',
          'an-array': [],
          'no-done': { seen: 12, ids: 'a' },
          'done-is-array': { done: ['a'] },
        },
        tests: {
          good: { best: 2, total: 3, at: AT },
          'no-date': { best: 1, total: 3 },
          'text-score': { best: '2', total: 3 },
          'zero-total': { best: 0, total: 0 },
          'not-an-object': 3,
        },
      }),
    );
    expect(parsed.lessons).toEqual({
      good: { seen: AT, ids: ['a', 'b'], done: { a: AT } },
      'no-done': { done: {} },
      'done-is-array': { done: {} },
    });
    expect(parsed.tests).toEqual({
      good: { best: 2, total: 3, at: AT },
      'no-date': { best: 1, total: 3, at: '' },
    });
  });

  it('drops a test result that cannot be a score', () => {
    const parsed = parseProgress(
      JSON.stringify({
        v: 1,
        tests: {
          'too-many': { best: 9, total: 3 },
          negative: { best: -1, total: 3 },
          fraction: { best: 1.5, total: 3 },
          'fraction-total': { best: 1, total: 2.5 },
          'negative-total': { best: 0, total: -3 },
          fine: { best: 3, total: 3 },
        },
      }),
    );
    expect(Object.keys(parsed.tests)).toEqual(['fine']);
  });

  it('tolerates lessons or tests that are not objects', () => {
    expect(parseProgress('{"v":1,"lessons":[1,2],"tests":"x"}')).toEqual(EMPTY);
  });
});

describe('lessonKey', () => {
  const EARLIER = '2026-12-28T10:00:00.000Z';

  it('drops the lesson number and nothing else', () => {
    expect(lessonKey('m06_x/l04_tool_use')).toBe('m06_x/tool_use');
    expect(lessonKey('m13_x/c05_secret_word')).toBe('m13_x/secret_word');
    expect(lessonKey('m06_x/tool_use')).toBe('m06_x/tool_use');
    expect(lessonKey('page:/kit/')).toBe('page:/kit/');
  });

  it('gives every lesson of the course a key of its own', () => {
    const ids = allLessons.map((lesson) => lesson.id);
    const seen = new Map<string, string>();
    const shared: string[] = [];
    for (const id of ids) {
      const other = seen.get(lessonKey(id));
      if (other) shared.push(`${other} and ${id}`);
      seen.set(lessonKey(id), id);
    }
    expect(ids.length).toBeGreaterThan(0);
    expect(shared, 'these lessons would share their ticks: rename one').toEqual([]);
  });

  it('finds ticks saved under full ids, also when two lessons swapped numbers', () => {
    const data = parseProgress(
      JSON.stringify({
        v: 1,
        lessons: {
          'm06_x/l03_output': { seen: AT, done: { a: AT } },
          'm06_x/l04_tools': { seen: AT, done: { b: AT } },
        },
      }),
    );
    expect(lessonProgress(data, 'm06_x/l04_output')?.done).toEqual({ a: AT });
    expect(lessonProgress(data, 'm06_x/l03_tools')?.done).toEqual({ b: AT });
  });

  it('joins two records of one lesson: every tick, the earliest dates', () => {
    const data = parseProgress(
      JSON.stringify({
        v: 1,
        lessons: {
          'm06_x/l04_tools': { seen: EARLIER, ids: ['a', 'b'], done: { a: AT, b: AT } },
          'm06_x/tools': { seen: AT, done: { a: EARLIER, c: AT } },
        },
      }),
    );
    expect(data.lessons).toEqual({
      'm06_x/tools': { seen: EARLIER, ids: ['a', 'b'], done: { a: EARLIER, b: AT, c: AT } },
    });
  });
});

describe('lessonCount', () => {
  it('counts the exercises on the page that are done', () => {
    expect(lessonCount(undefined)).toEqual({ done: 0, total: 0 });
    expect(lessonCount({ done: {} })).toEqual({ done: 0, total: 0 });
    expect(lessonCount({ ids: ['a', 'b', 'c'], done: { a: AT, c: AT } })).toEqual({
      done: 2,
      total: 3,
    });
  });

  it('ignores a done exercise that is no longer on the page', () => {
    expect(lessonCount({ ids: ['a', 'b'], done: { a: AT, gone: AT } })).toEqual({
      done: 1,
      total: 2,
    });
  });

  it('falls back to the done exercises when the page was never recorded', () => {
    expect(lessonCount({ done: { a: AT, b: AT } })).toEqual({ done: 2, total: 2 });
  });
});

describe('lessonState', () => {
  const state = (lesson?: LessonProgress) => lessonState(lesson);

  it('is "new" until the lesson is opened', () => {
    expect(state(undefined)).toBe('new');
    expect(state({ done: {} })).toBe('new');
    expect(state({ ids: ['a'], done: {} })).toBe('new');
  });

  it('is "seen" when opened with nothing done', () => {
    expect(state({ seen: AT, ids: ['a', 'b'], done: {} })).toBe('seen');
    expect(state({ seen: AT, ids: ['a'], done: { gone: AT } })).toBe('seen');
  });

  it('is "started" when some exercises are done, "done" when all are', () => {
    expect(state({ seen: AT, ids: ['a', 'b'], done: { a: AT } })).toBe('started');
    expect(state({ seen: AT, ids: ['a', 'b'], done: { a: AT, b: AT } })).toBe('done');
  });

  it('counts a lesson without exercises as done once it has been opened', () => {
    expect(state({ seen: AT, ids: [], done: {} })).toBe('done');
    expect(state({ seen: AT, done: {} })).toBe('done');
  });

  it('counts exercises done on a page that was never recorded', () => {
    expect(state({ done: { a: AT } })).toBe('done');
  });
});

describe('testPassed', () => {
  it('passes from the pass share on', () => {
    expect(TEST_PASS_SHARE).toBe(0.7);
    expect(testPassed(undefined)).toBe(false);
    expect(testPassed({ best: 7, total: 10, at: AT })).toBe(true);
    expect(testPassed({ best: 6, total: 10, at: AT })).toBe(false);
    expect(testPassed({ best: 2, total: 3, at: AT })).toBe(false);
    expect(testPassed({ best: 3, total: 3, at: AT })).toBe(true);
    expect(testPassed({ best: 0, total: 3, at: AT })).toBe(false);
  });
});

describe('without storage (server render, blocked storage)', () => {
  it('reads an empty record and writes nothing', () => {
    expect(typeof localStorage).toBe('undefined');
    expect(readProgress()).toEqual(EMPTY);
    expect(() => {
      recordVisit('m01_x/l01_y', ['a']);
      markDone('m01_x/l01_y', 'a');
      saveTestResult('m01_x', 2, 3);
      resetProgress();
    }).not.toThrow();
    expect(isDone('m01_x/l01_y', 'a')).toBe(false);
    expect(onProgress(() => {})).toBeTypeOf('function');
  });
});

describe('with storage', () => {
  let store: Map<string, string>;
  let target: EventTarget;

  beforeEach(() => {
    store = new Map();
    target = new EventTarget();
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => void store.set(key, value),
      removeItem: (key: string) => void store.delete(key),
    });
    vi.stubGlobal('window', target);
    vi.useFakeTimers();
    vi.setSystemTime(new Date(AT));
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('saveTestResult keeps the best score', () => {
    saveTestResult('m01_x', 2, 3);
    expect(readProgress().tests.m01_x).toEqual({ best: 2, total: 3, at: AT });

    vi.setSystemTime(new Date('2026-12-30T10:00:00.000Z'));
    saveTestResult('m01_x', 1, 3);
    saveTestResult('m01_x', 2, 3);
    expect(readProgress().tests.m01_x).toEqual({ best: 2, total: 3, at: AT });

    saveTestResult('m01_x', 3, 3);
    expect(readProgress().tests.m01_x).toEqual({
      best: 3,
      total: 3,
      at: '2026-12-30T10:00:00.000Z',
    });
  });

  it('saveTestResult starts over when the number of questions changed', () => {
    saveTestResult('m01_x', 3, 3);
    saveTestResult('m01_x', 4, 9);
    expect(readProgress().tests.m01_x).toMatchObject({ best: 4, total: 9 });
  });

  it('saveTestResult keeps modules apart', () => {
    saveTestResult('m01_x', 3, 3);
    saveTestResult('m02_y', 1, 6);
    expect(readProgress().tests).toMatchObject({
      m01_x: { best: 3, total: 3 },
      m02_y: { best: 1, total: 6 },
    });
  });

  it('recordVisit remembers the first visit and the current exercises, without repeats', () => {
    recordVisit('m01_x/l01_y', ['a', 'b', 'a']);
    expect(lessonProgress(readProgress(), 'm01_x/l01_y')).toEqual({
      seen: AT,
      ids: ['a', 'b'],
      done: {},
    });

    vi.setSystemTime(new Date('2026-12-30T10:00:00.000Z'));
    recordVisit('m01_x/l01_y', ['a', 'b', 'c']);
    expect(lessonProgress(readProgress(), 'm01_x/l01_y')).toEqual({
      seen: AT,
      ids: ['a', 'b', 'c'],
      done: {},
    });
  });

  it('markDone moves a lesson from seen to started to done', () => {
    const id = 'm01_x/l01_y';
    recordVisit(id, ['a', 'b']);
    expect(lessonState(lessonProgress(readProgress(), id))).toBe('seen');
    markDone(id, 'a');
    expect(isDone(id, 'a')).toBe(true);
    expect(isDone(id, 'b')).toBe(false);
    expect(lessonState(lessonProgress(readProgress(), id))).toBe('started');
    markDone(id, 'b');
    expect(lessonCount(lessonProgress(readProgress(), id))).toEqual({ done: 2, total: 2 });
    expect(lessonState(lessonProgress(readProgress(), id))).toBe('done');
  });

  it('tells listeners about real changes only', () => {
    const listener = vi.fn();
    const stop = onProgress(listener);
    markDone('m01_x/l01_y', 'a');
    expect(listener).toHaveBeenCalledTimes(1);
    markDone('m01_x/l01_y', 'a');
    recordVisit('m01_x/l01_y', []);
    expect(listener).toHaveBeenCalledTimes(2);
    recordVisit('m01_x/l01_y', []);
    saveTestResult('m01_x', 1, 3);
    saveTestResult('m01_x', 0, 3);
    expect(listener).toHaveBeenCalledTimes(3);
    stop();
    markDone('m01_x/l01_y', 'b');
    expect(listener).toHaveBeenCalledTimes(3);
  });

  it('hears changes made in another tab', () => {
    const listener = vi.fn();
    const stop = onProgress(listener);
    const storageEvent = (key: string | null) =>
      Object.assign(new Event('storage'), { key }) as Event;
    target.dispatchEvent(storageEvent(PROGRESS_KEY));
    target.dispatchEvent(storageEvent(null));
    target.dispatchEvent(storageEvent('aio-theme'));
    expect(listener).toHaveBeenCalledTimes(2);
    stop();
  });

  it('resetProgress removes everything and says so', () => {
    recordVisit('m01_x/l01_y', ['a']);
    saveTestResult('m01_x', 3, 3);
    const listener = vi.fn();
    target.addEventListener(PROGRESS_EVENT, listener);
    store.set('aio:known:v1', '["m01_x/a"]');
    resetProgress();
    expect(store.has(PROGRESS_KEY)).toBe(false);
    expect(store.has('aio:known:v1')).toBe(false);
    expect(readProgress()).toEqual(EMPTY);
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it('survives storage that throws', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('blocked');
      },
      setItem: () => {
        throw new Error('full');
      },
      removeItem: () => {
        throw new Error('blocked');
      },
    });
    expect(readProgress()).toEqual(EMPTY);
    expect(() => {
      markDone('m01_x/l01_y', 'a');
      saveTestResult('m01_x', 1, 3);
      resetProgress();
    }).not.toThrow();
  });

  it('survives a browser where reading localStorage itself throws', () => {
    vi.unstubAllGlobals();
    Object.defineProperty(globalThis, 'localStorage', {
      configurable: true,
      get() {
        throw new Error('SecurityError: storage is blocked');
      },
    });
    try {
      expect(readProgress()).toEqual(EMPTY);
      expect(() => {
        recordVisit('m01_x/l01_y', ['a']);
        markDone('m01_x/l01_y', 'a');
        saveTestResult('m01_x', 1, 3);
        resetProgress();
      }).not.toThrow();
      expect(isDone('m01_x/l01_y', 'a')).toBe(false);
    } finally {
      delete (globalThis as { localStorage?: unknown }).localStorage;
    }
  });

  it('reads a broken stored value as empty and repairs it on the next write', () => {
    store.set(PROGRESS_KEY, '{"v":1,"lessons":');
    expect(readProgress()).toEqual(EMPTY);
    markDone('m01_x/l01_y', 'a');
    expect(JSON.parse(store.get(PROGRESS_KEY)!)).toMatchObject({
      v: 1,
      lessons: { 'm01_x/y': { done: { a: AT } } },
    });
  });
});
