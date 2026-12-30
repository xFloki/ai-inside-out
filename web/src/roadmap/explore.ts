/**
 * Makes every `[data-stop="<lesson id>"]` inside `root` pickable: its roles light up (`data-role`
 * is picked, needs or next) and `DetailPanel.astro` says what it builds on and opens the way to.
 */
import { ancestors, children, type Graph } from './graph';

export interface Item {
  title: string;
  text: string;
  /** A line above the title. */
  label: string;
  needs: string[];
  href?: string;
  /** "guided lab" for the ones that are not a lesson. */
  form?: string;
  /** Its module. Named in the panel when it is not the module of the picked lesson. */
  group?: string;
}

export interface Explorer {
  /** Picks a lesson, scrolls to it and moves the focus to the panel. */
  jump: (id: string) => void;
}

export function explore(
  root: HTMLElement,
  items: Record<string, Item>,
  /** Called after every pick, with '' when the panel closes. */
  onPick?: (id: string) => void,
): Explorer {
  const graph: Graph = Object.fromEntries(
    Object.entries(items).map(([id, item]) => [id, item.needs]),
  );
  const buttons = new Map(
    Array.from(root.querySelectorAll<HTMLElement>('[data-stop]')).map((el) => [
      el.dataset.stop ?? '',
      el,
    ]),
  );
  const find = (name: string) => root.querySelector<HTMLElement>(`[data-${name}]`)!;
  const detail = find('detail');
  let picked = '';

  /** Long lists start short, so that the end of the list is always in sight. */
  const SHOWN = 3;
  const link = (text: string, action: () => void) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'jump';
    button.textContent = text;
    button.addEventListener('click', action);
    return button;
  };
  const fill = (name: string, ids: string[], all = false) => {
    find(`${name}-row`).hidden = ids.length === 0;
    const shown = all || ids.length <= SHOWN + 1 ? ids : ids.slice(0, SHOWN);
    const named = (id: string) => {
      const { title, group } = items[id];
      return group && group !== items[picked].group ? `${title} (${group})` : title;
    };
    const links = shown.map((id) => link(named(id), () => jump(id)));
    if (shown.length < ids.length) {
      links.push(
        link(`and ${ids.length - shown.length} more`, () => {
          fill(name, ids, true);
          find(name).querySelectorAll('button')[SHOWN].focus();
        }),
      );
    }
    find(name).replaceChildren(...links);
  };
  const jump = (id: string) => {
    pick(id);
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    buttons.get(id)?.scrollIntoView({ block: 'center', behavior: calm ? 'auto' : 'smooth' });
    find('d-title').focus({ preventScroll: true });
  };

  const pick = (id: string) => {
    picked = id;
    const item = items[id];
    root.toggleAttribute('data-picked', Boolean(item));
    detail.hidden = !item;
    const below = item ? ancestors(graph, id) : new Set<string>();
    const next = item ? children(graph, id) : [];
    for (const [other, button] of buttons) {
      button.dataset.role =
        other === id ? 'picked' : below.has(other) ? 'needs' : next.includes(other) ? 'next' : '';
      button.setAttribute('aria-pressed', String(other === id));
    }
    onPick?.(id);
    if (!item) return;
    find('d-scroller').scrollTop = 0;
    find('d-state').textContent = item.label;
    find('d-state').hidden = !item.label;
    find('d-title').textContent = item.title;
    find('d-text').textContent = item.text;
    const more = below.size - item.needs.length;
    find('d-needs-title').textContent =
      more > 0
        ? `Builds on (and ${more} behind ${item.needs.length > 1 ? 'those' : 'that'})`
        : 'Builds on';
    fill('d-needs', item.needs);
    fill('d-next', next);
    const open = find('d-open') as HTMLAnchorElement;
    open.hidden = !item.href;
    if (item.href) open.href = item.href;
    open.textContent = item.form === 'guided lab' ? 'Open the lab' : 'Open the lesson';
  };

  /** The panel opens over the foot of the window: keep the picked lesson above it. */
  const uncover = (id: string) => {
    const button = buttons.get(id)?.getBoundingClientRect();
    const top = detail.getBoundingClientRect().top;
    if (button && button.bottom > top - 12) window.scrollBy(0, button.bottom - top + 12);
  };

  for (const [id, button] of buttons) {
    button.setAttribute('role', 'button');
    button.setAttribute('aria-pressed', 'false');
    button.addEventListener('click', (event) => {
      // A new tab or window still opens the lesson.
      if (event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      pick(picked === id ? '' : id);
      if (!picked) return;
      uncover(id);
      // From the keyboard (no pointer detail) the panel is the next thing to read.
      if (event.detail === 0) find('d-title').focus({ preventScroll: true });
    });
    button.addEventListener('keydown', (event) => {
      if (event.key !== ' ' || button.tagName !== 'A') return;
      event.preventDefault();
      button.click();
    });
    button.addEventListener('focus', () => {
      if (picked) uncover(id);
    });
  }
  // A fade at the foot of the panel while there is more to scroll to.
  const scroller = find('d-scroller');
  const fade = () => {
    const rest = scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop;
    detail.toggleAttribute('data-more', rest > 4);
  };
  scroller.addEventListener('scroll', fade, { passive: true });
  const watch = new ResizeObserver(fade);
  watch.observe(scroller);
  for (const child of scroller.children) watch.observe(child);

  const close = () => {
    const back = buttons.get(picked);
    pick('');
    back?.focus({ preventScroll: true });
  };
  find('d-close').addEventListener('click', close);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && picked && !document.querySelector('dialog[open]')) close();
  });
  return { jump };
}
