/**
 * Shows saved progress (kit/exercises/progress.ts) on pages that are otherwise static.
 * Browser only: imported from the <script> of CourseMap.astro, LessonProgress.astro and the
 * module page. The server render leaves empty, fixed-size slots, and this fills them, so
 * nothing moves when the marks arrive and a page without JavaScript or storage stays as it is.
 *
 * The hooks, all data attributes:
 *
 *   <span data-lesson-id="m01_x/l01_y"></span>        a lesson's mark: opened, started, done
 *   <span data-mark-key="seen|started|done"></span>   the same mark, fixed, for a legend
 *   <li data-module-test="m01_x">… <span data-test-best></span></li>   a test's best score
 *   <div data-progress-panel>                         shown only when storage works
 *     <div data-progress-reset> [data-reset-ask] [data-reset-confirm] [data-reset-yes]
 *                               [data-reset-no] [data-reset-status]
 *   <div data-lesson-progress data-lesson-id="…">     the line at the end of a lesson:
 *     [data-lp-pips] [data-lp-text] [data-lp-test]
 */
import {
  lessonCount,
  lessonState,
  onProgress,
  lessonProgress,
  readProgress,
  recordVisit,
  resetProgress,
  testPassed,
  type LessonState,
  type ProgressData,
} from '@kit/exercises/progress';

const SVG_NS = 'http://www.w3.org/2000/svg';

function svgEl(tag: string, attrs: Record<string, string>): SVGElement {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) el.setAttribute(name, value);
  return el;
}

/** Open ring: opened. Half ring: started. Disc with a tick: done. Ink only, no hue. */
function markSvg(state: Exclude<LessonState, 'new'>): SVGElement {
  const svg = svgEl('svg', { viewBox: '0 0 16 16', width: '14', height: '14' });
  svg.setAttribute('aria-hidden', 'true');
  if (state === 'done') {
    svg.append(
      svgEl('circle', { cx: '8', cy: '8', r: '7', fill: 'currentColor' }),
      svgEl('path', {
        d: 'M4.6 8.3 7 10.6l4.4-5',
        fill: 'none',
        stroke: 'var(--paper)',
        'stroke-width': '1.75',
        'stroke-linecap': 'round',
        'stroke-linejoin': 'round',
      }),
    );
    return svg;
  }
  svg.append(
    svgEl('circle', {
      cx: '8',
      cy: '8',
      r: '6.25',
      fill: 'none',
      stroke: 'currentColor',
      'stroke-width': '1.5',
    }),
  );
  if (state === 'started') {
    svg.append(svgEl('path', { d: 'M8 1.75a6.25 6.25 0 0 0 0 12.5z', fill: 'currentColor' }));
  }
  return svg;
}

function hiddenText(text: string): HTMLElement {
  const span = document.createElement('span');
  span.className = 'visually-hidden';
  span.textContent = text;
  return span;
}

/** Draws one mark into its slot. `label` is its text alternative (tooltip and hidden text). */
function paintMark(slot: HTMLElement, state: LessonState, label: string): void {
  if (slot.dataset.state === state && slot.title === label) return;
  slot.dataset.state = state;
  if (state === 'new') {
    slot.replaceChildren();
    slot.removeAttribute('title');
    return;
  }
  slot.title = label;
  slot.replaceChildren(markSvg(state), hiddenText(` (${label.toLowerCase()})`));
}

function lessonLabel(state: LessonState, done: number, total: number): string {
  if (state === 'seen') return 'Opened';
  if (state === 'started') return `Started: ${done} of ${total} exercises done`;
  if (state === 'done') return total > 0 ? 'Done: every exercise completed' : 'Done';
  return '';
}

function paintLessons(data: ProgressData): void {
  for (const slot of document.querySelectorAll<HTMLElement>('span[data-lesson-id]')) {
    const lesson = lessonProgress(data, slot.dataset.lessonId ?? '');
    const state = lessonState(lesson);
    const { done, total } = lessonCount(lesson);
    paintMark(slot, state, lessonLabel(state, done, total));
  }
}

function paintTests(data: ProgressData): void {
  for (const entry of document.querySelectorAll<HTMLElement>('[data-module-test]')) {
    const slot = entry.querySelector<HTMLElement>('[data-test-best]');
    if (!slot) continue;
    const result = data.tests[entry.dataset.moduleTest ?? ''];
    const passed = testPassed(result);
    const key = result ? `${result.best}/${result.total}` : '';
    if (slot.dataset.shown === key) continue;
    slot.dataset.shown = key;
    if (!result) {
      slot.replaceChildren();
      slot.removeAttribute('title');
      delete entry.dataset.passed;
      continue;
    }
    slot.title = `Your best: ${result.best} of ${result.total}${passed ? ', passed' : ''}`;
    const text = document.createElement('span');
    text.textContent = `best ${key}`;
    slot.replaceChildren(text);
    if (passed) slot.append(markSvg('done'), hiddenText(' (passed)'));
    entry.dataset.passed = String(passed);
  }
}

function paintKey(): void {
  for (const slot of document.querySelectorAll<HTMLElement>('[data-mark-key]')) {
    const state = slot.dataset.markKey;
    if (state === 'seen' || state === 'started' || state === 'done') {
      slot.dataset.state = state;
      slot.replaceChildren(markSvg(state));
    }
  }
}

/** Can this browser keep progress? False in some private modes and when storage is blocked. */
export function storageWorks(): boolean {
  try {
    const probe = 'aio:probe';
    localStorage.setItem(probe, '1');
    localStorage.removeItem(probe);
    return true;
  } catch {
    return false;
  }
}

/** "Reset my progress", with the confirmation inline: no dialog. */
function initReset(root: HTMLElement): void {
  const ask = root.querySelector<HTMLButtonElement>('[data-reset-ask]');
  const confirm = root.querySelector<HTMLElement>('[data-reset-confirm]');
  const yes = root.querySelector<HTMLButtonElement>('[data-reset-yes]');
  const no = root.querySelector<HTMLButtonElement>('[data-reset-no]');
  const status = root.querySelector<HTMLElement>('[data-reset-status]');
  if (!ask || !confirm || !yes || !no) return;

  const show = (confirming: boolean) => {
    ask.hidden = confirming;
    confirm.hidden = !confirming;
  };
  ask.addEventListener('click', () => {
    if (status) status.textContent = '';
    show(true);
    no.focus(); // The safe choice gets the focus: a second Enter cancels.
  });
  no.addEventListener('click', () => {
    show(false);
    ask.focus();
  });
  yes.addEventListener('click', () => {
    resetProgress();
    show(false);
    if (status) status.textContent = 'Progress reset.';
    ask.focus();
  });
  confirm.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') no.click();
  });
}

/** Course map and module page: lesson marks, test scores, the legend and the reset. */
export function initProgressMarks(): void {
  if (!storageWorks()) return;
  const paint = () => {
    const data = readProgress();
    paintLessons(data);
    paintTests(data);
  };
  paintKey();
  paint();
  onProgress(paint);
  for (const panel of document.querySelectorAll<HTMLElement>('[data-progress-panel]')) {
    panel.dataset.ready = '';
  }
  document.querySelectorAll<HTMLElement>('[data-progress-reset]').forEach(initReset);
}

/** The ids of the exercises inside `root`, in page order, without repeats. */
export function exerciseIds(root: ParentNode): string[] {
  const ids = new Set<string>();
  for (const el of root.querySelectorAll<HTMLElement>('[data-exercise], [data-quiz]')) {
    const id = el.dataset.exercise || el.dataset.quiz;
    if (id) ids.add(id);
  }
  return [...ids];
}

function progressText(done: number, total: number): string {
  if (done < total) return `Exercises on this page: ${done} of ${total} done`;
  return total === 1 ? 'The exercise on this page is done.' : `All ${total} exercises done.`;
}

/**
 * The line at the end of a lesson. Records the visit and the exercises the page has, then
 * keeps "2 of 5 done" and its pips current while the learner works through them.
 */
export function initLessonProgress(): void {
  for (const root of document.querySelectorAll<HTMLElement>('[data-lesson-progress]')) {
    const lessonId = root.dataset.lessonId;
    const article = root.closest<HTMLElement>('[data-lesson]');
    const text = root.querySelector<HTMLElement>('[data-lp-text]');
    const pips = root.querySelector<HTMLElement>('[data-lp-pips]');
    const test = root.querySelector<HTMLElement>('[data-lp-test]');
    if (!lessonId || !article || !text || !pips) continue;

    const ids = exerciseIds(article);
    const works = storageWorks();
    if (works) recordVisit(lessonId, ids);
    if (ids.length === 0 || !works) {
      root.hidden = true;
      continue;
    }

    pips.replaceChildren(
      ...ids.map(() => {
        const pip = document.createElement('span');
        pip.className = 'pip';
        return pip;
      }),
    );
    const paint = () => {
      const done = lessonProgress(readProgress(), lessonId)?.done ?? {};
      const count = ids.filter((id) => done[id]).length;
      ids.forEach((id, i) => {
        (pips.children[i] as HTMLElement).dataset.done = String(Boolean(done[id]));
      });
      const line = progressText(count, ids.length);
      if (text.textContent !== line) text.textContent = line;
      if (test) test.hidden = count < ids.length;
      root.dataset.complete = String(count >= ids.length);
    };
    paint();
    onProgress(paint);
    root.hidden = false;
    root.dataset.ready = '';
  }
}
