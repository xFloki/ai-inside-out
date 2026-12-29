<!--
  OrderSteps: put the steps of a flow in order. The learner drags the rows (or moves them
  with the arrow buttons or the keyboard) and presses Check; every row is then marked as in
  place or out of place. All rows in place solves it.

  In lesson MDX (it is an island, so it needs a client directive):

    import { OrderSteps } from '@kit';

    <OrderSteps client:visible
      id="training-loop"
      question="Put the four steps of one training step in order."
      steps={[
        'Run the model on a batch to get predictions',
        'Measure the loss against the targets',
        'Compute the gradient of the loss for every parameter',
        'Update every parameter: `w = w - lr * grad`',
      ]}
      explain="Each step needs the one before it: the loss needs predictions, the gradient needs the loss, and the update needs the gradient."
    />

  Write `steps` in the correct order. The page shows them in a fixed shuffle that depends
  only on `id`, so the exercise looks the same on every visit and never starts solved.

  Three ways to move a row: drag it by its handle (mouse, pen or finger); press its "move up"
  and "move down" buttons; or focus the handle, press Space or Enter to pick the row up, the
  up and down arrow keys to move it, Space or Enter to drop it, Escape to put it back.

  After two failed checks the learner may ask to see the order; that does not count as done.
  The state survives a reload of the tab (sessionStorage); the "done" mark is saved for the
  lesson (localStorage, through Shell).

  Text formatting in `question`, `steps` and `explain`: `backticks` become inline code.
  Nothing else is interpreted.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { flip } from 'svelte/animate';
  import { cubicOut } from 'svelte/easing';
  import Button from '../Button.svelte';
  import { prefersReducedMotion } from '../timeline.svelte';
  import Marks from './Marks.svelte';
  import Shell from './Shell.svelte';
  import {
    clampDrag,
    countInPlace,
    dropIndex,
    isPermutation,
    isSolved,
    moveItem,
    positionDuringDrag,
    shiftFor,
    slotTop,
    type RowBox,
  } from './order';
  import { shuffledOrder } from './questions';
  import { richParts } from './rich';

  interface Props {
    /** Unique on the page; decides the shuffle, and is the key under which state and completion are saved. Lowercase, digits, dashes. */
    id: string;
    /** The task, e.g. "Put the four steps of one training step in order." */
    question: string;
    /** The steps, written in the CORRECT order. Three or more, all different. */
    steps: string[];
    /** Why this is the order. Shown once the exercise is solved or the order is revealed. */
    explain: string;
    /** Show the position numbers 1…n in front of the rows. */
    numbered?: boolean;
    /** For wrappers: called when the learner gets the order right. */
    onsolve?: () => void;
  }

  let { id, question, steps, explain, numbered = true, onsolve }: Props = $props();

  // The steps and the id decide the exercise; they are read once, as written in the lesson.
  /* svelte-ignore state_referenced_locally */
  const count = steps.length;
  /* svelte-ignore state_referenced_locally */
  const initial = shuffledOrder(count, id);

  /* svelte-ignore state_referenced_locally */
  {
    const where = `OrderSteps "${id}"`;
    if (count < 3) throw new Error(`${where}: give three steps or more.`);
    if (new Set(steps).size !== count) throw new Error(`${where}: two steps have the same text.`);
  }

  const uid = $props.id();
  const hintId = `${uid}-hint`;
  /** How long a row takes to slide to its new place. */
  const SLIDE_MS = 160;

  /** Step indices in display order; `[0, 1, 2, …]` is the solution. */
  let order = $state([...initial]);
  /** The verdict of the last check is on show. Any move clears it. */
  let checked = $state(false);
  /** Checks that found the order wrong. */
  let fails = $state(0);
  /** The learner asked to see the order. */
  let revealed = $state(false);
  /** Keyboard: the step that is picked up, and the order to go back to on Escape. */
  let grabbed = $state<number | null>(null);
  let before: number[] = [];
  /** Pointer: the drag in progress. Rows are measured once, when it starts. */
  let drag = $state<{
    step: number;
    pointerId: number;
    from: number;
    to: number;
    dy: number;
    startY: number;
    rows: RowBox[];
  } | null>(null);
  /** Read out by screen readers after every move. */
  let announcement = $state('');
  let slideMs = $state(0);
  /** True while we put the focus back on a row that moved: that blur is not the learner leaving. */
  let refocusing = false;

  let listEl = $state<HTMLOListElement | null>(null);
  let actionsEl = $state<HTMLElement | null>(null);

  const solved = $derived(checked && isSolved(order));
  const locked = $derived(solved || revealed);
  const inPlace = $derived(countInPlace(order));

  /** A step's text without the backticks, for labels and announcements. */
  const plain = (step: number) => steps[step].replaceAll('`', '');
  const place = (position: number) => `position ${position + 1} of ${count}`;

  // ── Saved state (this tab only) ──────────────────────────
  const storageKey = $derived(`aio-order:${id}`);

  function save() {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({ order, checked, fails, revealed }));
    } catch {
      // Storage may be unavailable (private mode): the exercise still works.
    }
  }

  onMount(() => {
    slideMs = prefersReducedMotion() ? 0 : SLIDE_MS;
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (!raw) return;
      const saved = JSON.parse(raw) as Record<string, unknown>;
      if (!isPermutation(saved.order, count)) return;
      order = saved.order;
      revealed = saved.revealed === true && isSolved(order);
      checked = saved.checked === true && !revealed;
      fails = typeof saved.fails === 'number' && saved.fails > 0 ? Math.floor(saved.fails) : 0;
    } catch {
      // A broken entry is ignored.
    }
  });

  // ── Moving rows ──────────────────────────────────────────
  /**
   * Shows a new order. Rows keep their DOM nodes, so the node that had the focus may be
   * moved and lose it: `keep` (default: whatever has the focus now) gets it back.
   */
  async function show(next: number[], keep?: HTMLElement | null) {
    const holder = keep ?? (document.activeElement as HTMLElement | null);
    refocusing = true;
    order = next;
    checked = false;
    save();
    await tick();
    if (holder && listEl?.contains(holder) && document.activeElement !== holder) holder.focus();
    refocusing = false;
  }

  /** One position up (-1) or down (+1): the arrow buttons, and the arrow keys on a picked-up row. */
  function nudge(step: number, direction: -1 | 1) {
    if (locked) return;
    const position = order.indexOf(step);
    const target = position + direction;
    if (target < 0 || target >= count) {
      announcement = `${plain(step)} is already ${direction < 0 ? 'first' : 'last'}.`;
      return;
    }
    announcement = `${plain(step)}, ${place(target)}.`;
    void show(moveItem(order, position, target));
  }

  function pickUp(step: number) {
    before = [...order];
    grabbed = step;
    announcement = `Picked up ${plain(step)}, ${place(order.indexOf(step))}. Use the up and down arrow keys to move it, Space or Enter to drop it, Escape to cancel.`;
  }

  function drop() {
    if (grabbed === null) return;
    announcement = `Dropped ${plain(grabbed)} at ${place(order.indexOf(grabbed))}.`;
    grabbed = null;
  }

  function cancel() {
    if (grabbed === null) return;
    const step = grabbed;
    grabbed = null;
    announcement = `Move canceled. ${plain(step)} is back at ${place(before.indexOf(step))}.`;
    void show([...before]);
  }

  /** Space and Enter on the handle arrive as a click without a pointer (`detail` 0). */
  function onHandleClick(event: MouseEvent, step: number) {
    if (locked || event.detail !== 0) return;
    if (grabbed === step) drop();
    else pickUp(step);
  }

  function onHandleKey(event: KeyboardEvent, step: number) {
    if (event.key === 'Escape' && drag) {
      event.preventDefault();
      drag = null;
      return;
    }
    if (grabbed !== step) return;
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault(); // the page must not scroll
      nudge(step, event.key === 'ArrowUp' ? -1 : 1);
    } else if (event.key === 'Escape') {
      event.preventDefault();
      cancel();
    }
  }

  /** Tabbing away from a picked-up row drops it where it is. */
  function onHandleBlur(step: number) {
    if (!refocusing && grabbed === step) drop();
  }

  // ── Dragging with a pointer ──────────────────────────────
  function onPointerDown(event: PointerEvent, step: number) {
    if (locked || drag || event.button !== 0 || !listEl) return;
    if (grabbed !== null) drop();
    const listTop = listEl.getBoundingClientRect().top;
    const rows = [...listEl.querySelectorAll<HTMLElement>(':scope > li')].map((row) => {
      const box = row.getBoundingClientRect();
      return { top: box.top - listTop, height: box.height };
    });
    const from = order.indexOf(step);
    (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    drag = {
      step,
      pointerId: event.pointerId,
      from,
      to: from,
      dy: 0,
      startY: event.clientY + window.scrollY,
      rows,
    };
  }

  function onPointerMove(event: PointerEvent) {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const dy = clampDrag(drag.rows, drag.from, event.clientY + window.scrollY - drag.startY);
    drag.dy = dy;
    drag.to = dropIndex(drag.rows, drag.from, dy);
  }

  function onPointerUp(event: PointerEvent) {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const { step, from, to } = drag;
    drag = null;
    if (to === from) return;
    announcement = `${plain(step)}, ${place(to)}.`;
    void show(moveItem(order, from, to), event.currentTarget as HTMLElement);
  }

  /** During a drag: the dragged row follows the pointer, the rows in its way step aside. */
  function offset(step: number, position: number): string | undefined {
    if (!drag) return undefined;
    if (drag.step === step) return `translateY(${drag.dy}px)`;
    const shift = shiftFor(drag.rows, position, drag.from, drag.to);
    return shift ? `translateY(${shift}px)` : undefined;
  }

  function onPointerCancel(event: PointerEvent) {
    if (drag && event.pointerId === drag.pointerId) drag = null;
  }

  // ── Check, reveal, retry ─────────────────────────────────
  /** The button that was pressed may be gone: hand the focus to the one that replaced it. */
  async function focusAction() {
    await tick();
    actionsEl?.querySelector<HTMLElement>('button:not(:disabled)')?.focus();
  }

  function check() {
    if (locked || checked) return;
    grabbed = null;
    checked = true;
    if (isSolved(order)) {
      announcement = '';
      onsolve?.();
      void focusAction();
    } else {
      fails += 1;
    }
    save();
  }

  function reveal() {
    grabbed = null;
    order = initial.map((_, i) => i);
    checked = false;
    revealed = true;
    announcement = '';
    save();
    void focusAction();
  }

  async function retry() {
    order = [...initial];
    checked = false;
    revealed = false;
    fails = 0;
    grabbed = null;
    announcement = '';
    save();
    await tick();
    listEl?.querySelector<HTMLElement>('.handle')?.focus();
  }
</script>

{#snippet rich(value: string)}
  {#each richParts(value) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

<Shell
  {id}
  kind="Put in order"
  {question}
  {solved}
  status={solved ? 'correct' : revealed ? 'revealed' : checked ? 'incorrect' : 'open'}
>
  <div class="list">
    <ol class={['steps', drag && 'is-dragging']} role="list" bind:this={listEl}>
      {#each order as step, i (step)}
        <li
          class={[
            'row',
            (drag?.step === step || grabbed === step) && 'is-lifted',
            drag?.step === step && 'is-dragged',
          ]}
          data-step={step}
          data-verdict={checked ? (step === i ? 'right' : 'wrong') : undefined}
          style:transform={offset(step, i)}
          animate:flip={{ duration: slideMs, easing: cubicOut }}
        >
          <button
            type="button"
            class="handle"
            aria-label="Reorder: {plain(step)}"
            aria-describedby={hintId}
            aria-pressed={grabbed === step}
            disabled={locked}
            onpointerdown={(event) => onPointerDown(event, step)}
            onpointermove={onPointerMove}
            onpointerup={onPointerUp}
            onpointercancel={onPointerCancel}
            onclick={(event) => onHandleClick(event, step)}
            onkeydown={(event) => onHandleKey(event, step)}
            onblur={() => onHandleBlur(step)}
          >
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
              <g fill="currentColor">
                <circle cx="5.5" cy="3" r="1.5" /><circle cx="10.5" cy="3" r="1.5" />
                <circle cx="5.5" cy="8" r="1.5" /><circle cx="10.5" cy="8" r="1.5" />
                <circle cx="5.5" cy="13" r="1.5" /><circle cx="10.5" cy="13" r="1.5" />
              </g>
            </svg>
          </button>
          {#if numbered}
            <span class="num" aria-hidden="true">
              {(drag ? positionDuringDrag(i, drag.from, drag.to) : i) + 1}
            </span>
          {/if}
          <span class="text">{@render rich(steps[step])}</span>
          {#if checked}
            <span class="tag">
              {#if step === i}
                <Marks kind="right" /><span>in place</span>
              {:else}
                <Marks kind="wrong" /><span>out of place</span>
              {/if}
            </span>
          {/if}
          <span class="nudge" hidden={locked}>
            <button
              type="button"
              class="arrow"
              aria-label="Move up: {plain(step)}"
              aria-disabled={i === 0}
              disabled={locked}
              onclick={() => nudge(step, -1)}
            >
              <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
                <path
                  d="M3.5 10 8 5.5l4.5 4.5"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.75"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </button>
            <button
              type="button"
              class="arrow"
              aria-label="Move down: {plain(step)}"
              aria-disabled={i === count - 1}
              disabled={locked}
              onclick={() => nudge(step, 1)}
            >
              <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
                <path
                  d="M3.5 6 8 10.5 12.5 6"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.75"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </button>
          </span>
        </li>
      {/each}
    </ol>
    {#if drag}
      <!-- Where the row lands if it is let go now. -->
      <div
        class="slot"
        aria-hidden="true"
        style:top="{slotTop(drag.rows, drag.from, drag.to)}px"
        style:height="{drag.rows[drag.from].height}px"
      ></div>
    {/if}
  </div>
  <p class="visually-hidden" id={hintId}>
    Press Space or Enter to pick this step up, the up and down arrow keys to move it, Space or Enter
    to drop it, Escape to cancel.
  </p>
  <p class="visually-hidden" aria-live="assertive" aria-atomic="true">{announcement}</p>

  {#snippet actions()}
    <span class="swap" bind:this={actionsEl}>
      {#if locked}
        <Button variant="quiet" onclick={retry}>Try again</Button>
      {:else}
        <Button onclick={check} disabled={checked}>Check</Button>
        {#if fails >= 2}
          <Button variant="quiet" onclick={reveal}>Show the order</Button>
        {/if}
      {/if}
    </span>
  {/snippet}

  {#snippet feedback()}
    {#if solved}
      <p class="line"><Marks kind="right" /><span><strong>That is the order.</strong></span></p>
      <p>{@render rich(explain)}</p>
    {:else if revealed}
      <p class="line"><span><strong>This is the order.</strong></span></p>
      <p>{@render rich(explain)}</p>
    {:else if checked}
      <p class="line">
        <Marks kind="wrong" />
        <span>
          <strong>Not yet.</strong>
          {#if inPlace === 0}
            No step is in place.
          {:else if inPlace === 1}
            1 of {count} steps is in place.
          {:else}
            {inPlace} of {count} steps are in place.
          {/if}
          Move the others and check again.
        </span>
      </p>
    {/if}
  {/snippet}
</Shell>

<style>
  .list {
    position: relative;
  }
  .steps {
    list-style: none;
    margin: 0;
    padding: 0;
    border-bottom: 1px solid var(--line);
  }
  .steps.is-dragging {
    user-select: none;
    -webkit-user-select: none;
  }
  .row {
    position: relative;
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-height: 3.25rem;
    margin: 0;
    padding: var(--sp-1) 0;
    border-top: 1px solid var(--line);
  }
  /* While one row is dragged the others slide out of its way. */
  .is-dragging .row:not(.is-dragged) {
    transition: transform var(--t-fast) var(--ease);
  }
  /* Picked up, by pointer or keyboard: an ink frame on raised paper. No shadow. */
  .row.is-lifted {
    z-index: 2;
    background: var(--surface-raised);
    outline: 2px solid var(--text);
    outline-offset: -1px;
    border-top-color: transparent;
    border-radius: var(--r-page);
  }
  .row.is-dragged {
    cursor: grabbing;
  }
  .slot {
    position: absolute;
    left: 0;
    right: 0;
    border: 1px dashed var(--text-2);
    border-radius: var(--r-page);
    background: color-mix(in oklab, var(--text) 6%, transparent);
    pointer-events: none;
    transition: top var(--t-fast) var(--ease);
  }

  .handle,
  .arrow {
    flex: none;
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    padding: 0;
    border: 0;
    border-radius: var(--r-ctl);
    background: transparent;
    color: var(--text-2);
    cursor: pointer;
    transition:
      background var(--t-fast) var(--ease),
      color var(--t-fast) var(--ease);
  }
  .handle {
    /* The grip has room inside the button already: pull the number a little closer. */
    margin-right: calc(-1 * var(--sp-1));
    cursor: grab;
    /* Only the handle swallows touch gestures: the rest of the row still scrolls the page. */
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
    -webkit-touch-callout: none;
  }
  .handle:hover:not(:disabled),
  .arrow:hover:not(:disabled, [aria-disabled='true']) {
    background: color-mix(in oklab, var(--text) 10%, transparent);
    color: var(--text);
  }
  .handle:focus-visible,
  .arrow:focus-visible {
    outline: var(--focus);
    outline-offset: -3px;
    border-radius: var(--r-ctl);
  }
  .handle[aria-pressed='true'],
  .is-dragged .handle {
    background: var(--text);
    color: var(--surface);
    cursor: grabbing;
  }
  /* A picked-up handle is ink already: its focus ring is drawn inside, in paper. */
  .handle[aria-pressed='true']:focus-visible {
    outline-color: var(--surface);
    outline-offset: -5px;
  }
  .handle:disabled {
    opacity: 0.3;
    cursor: default;
  }
  .arrow[aria-disabled='true'] {
    opacity: 0.3;
    cursor: default;
  }
  .nudge {
    flex: none;
    display: flex;
  }
  /* Solved or revealed: the arrows leave and the verdicts line up on the right. */
  .nudge[hidden] {
    display: none;
  }

  .num {
    flex: none;
    min-width: 1.25rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    font-weight: 600;
    text-align: center;
    color: var(--text-2);
  }
  .text {
    flex: 1 1 auto;
    min-width: 0;
    padding-block: var(--sp-1);
  }
  .row[data-verdict='right'] .text {
    font-weight: 600;
  }
  .tag {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }

  .line {
    display: flex;
    align-items: flex-start;
    gap: 0.5em;
  }
  .line > :global(svg) {
    margin-top: 0.25rem;
  }
  .swap {
    display: contents;
  }

  @media (max-width: 26rem) {
    .row {
      gap: var(--sp-1);
    }
    .tag span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .is-dragging .row:not(.is-dragged),
    .slot {
      transition: none;
    }
  }
</style>
