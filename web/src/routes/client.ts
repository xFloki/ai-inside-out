/**
 * Browser side of the route pages and the picker. Hooks:
 *
 *   [data-route-cta="<lesson ids>"]  in a link: becomes "Continue: <stop>" once followed
 *   a[data-route-go="<route id>"]    a stop: clicking it starts following that route
 *   [data-route-card="<route id>"]   the holder of both, so the link knows its route
 */
import { initProgressMarks } from '@/components/progress-marks';
import { onProgress, readProgress } from '@kit/exercises/progress';
import { follow, readFollowing, resumeAt, ROUTE_EVENT } from './following';

function paint(): void {
  const following = readFollowing();
  const progress = readProgress();
  for (const text of document.querySelectorAll<HTMLElement>('[data-route-cta]')) {
    const card = text.closest<HTMLElement>('[data-route-card]');
    const button = text.closest('a');
    if (!card || !button) continue;
    const id = card.dataset.routeCard ?? '';
    const stops = (text.dataset.routeCta ?? '').split(' ');
    if (following?.id !== id) continue;
    const all = Array.from(card.querySelectorAll<HTMLElement>('[data-lesson-id]'));
    const ids = all.map((slot) => slot.dataset.lessonId ?? '');
    const at = resumeAt(stops, progress, following.at, ids);
    const mark = at && card.querySelector(`[data-lesson-id="${at}"]`);
    const stop = mark && mark.parentElement?.querySelector<HTMLAnchorElement>('a[data-route-go]');
    if (at && !stop) continue;
    text.textContent = stop ? `Continue: ${stop.textContent?.trim()}` : 'Done. See what comes next';
    if (stop) button.href = stop.href;
    button.dataset.routeGo = id;
  }
}

export function initRoutes(): void {
  initProgressMarks();
  paint();
  onProgress(paint);
  window.addEventListener(ROUTE_EVENT, paint);
  // Back from a lesson with the browser's Back button: the page may come from its cache.
  window.addEventListener('pageshow', (event) => event.persisted && paint());
  document.addEventListener('click', (event) => {
    const link = (event.target as Element | null)?.closest<HTMLElement>('[data-route-go]');
    const id = link?.dataset.routeGo;
    if (id && readFollowing()?.id !== id) follow({ id });
  });
}
