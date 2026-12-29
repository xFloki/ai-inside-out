/**
 * Browser side of the route pages and the picker. Hooks:
 *
 *   [data-route-card="<route id>"]   holds one route: its stops, their marks and the button
 *   [data-route-cta="<lesson ids>"]  in the button's link: becomes "Continue: <stop>"
 *   a[data-route-go="<route id>"]    a stop: clicking it follows that route from there
 */
import { initProgressMarks } from '@/components/progress-marks';
import { readProgress } from '@kit/exercises/progress';
import { follow, onFollowing, readFollowing, resumeAt } from './following';

function stopLink(card: HTMLElement, lesson: string): HTMLAnchorElement | null | undefined {
  return card
    .querySelector(`[data-lesson-id="${lesson}"]`)
    ?.parentElement?.querySelector<HTMLAnchorElement>('a[data-route-go]');
}

function paint(): void {
  const { at } = readFollowing();
  const progress = readProgress();
  for (const text of document.querySelectorAll<HTMLElement>('[data-route-cta]')) {
    const card = text.closest<HTMLElement>('[data-route-card]');
    const button = text.closest('a');
    if (!card || !button) continue;
    // What the server rendered, for a route that is not begun or was reset.
    text.dataset.start ??= text.textContent?.trim() ?? '';
    button.dataset.start ??= button.getAttribute('href') ?? '';
    const place = at[card.dataset.routeCard ?? ''];
    if (!place) {
      text.textContent = text.dataset.start;
      button.href = button.dataset.start;
      continue;
    }
    const slots = Array.from(card.querySelectorAll<HTMLElement>('[data-lesson-id]'));
    const all = slots.map((slot) => slot.dataset.lessonId ?? '');
    const next = resumeAt((text.dataset.routeCta ?? '').split(' '), progress, place, all);
    const link = next && stopLink(card, next);
    text.textContent = link ? `Continue: ${link.textContent?.trim()}` : 'Done. See what comes next';
    button.href = link ? link.href : (card.dataset.routeEnd ?? button.dataset.start);
  }
}

export function initRoutes(): void {
  initProgressMarks();
  paint();
  onFollowing(paint);
  // `auxclick` too: a stop opened in a new tab follows the route as well.
  for (const type of ['click', 'auxclick']) {
    document.addEventListener(type, (event) => {
      const link = (event.target as Element | null)?.closest('a');
      const card = link?.closest<HTMLElement>('[data-route-card]');
      const id = card?.dataset.routeCard;
      if (!link || !card || !id) return;
      const slot = Array.from(card.querySelectorAll<HTMLElement>('[data-lesson-id]')).find(
        (el) => stopLink(card, el.dataset.lessonId ?? '')?.href === link.href,
      );
      if (!slot) return;
      follow(id, slot.dataset.lessonId);
      paint();
    });
  }
}
