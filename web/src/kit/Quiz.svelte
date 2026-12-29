<!--
  Quiz: one multiple-choice question, set on paper in the reading column.

  In lesson MDX (it is an island, so it needs a client directive):

    import Quiz from '@kit/Quiz.svelte';

    <Quiz client:visible
      id="lr-too-high"
      question="The loss doubles at every step. What should you change first?"
      options={['Add more data', 'Lower the learning rate', 'Train for longer']}
      answer={1}
      explain="A loss that grows means each step overshoots the minimum. A smaller `learning_rate` fixes that."
      explanations={['More data does not stop a step from overshooting.', '', 'More steps only make it diverge further.']}
    />

  The learner picks an option and presses Check. A wrong answer gets that
  option's feedback (from `explanations`) and can be retried or revealed; the
  right answer shows `explain`. With an `id`, the state survives a reload of
  the tab (sessionStorage), and a solved quiz is saved as done for its lesson
  (localStorage, see exercises/progress.ts): on a later visit it comes back
  solved, with a "done" mark. Looking at the answer does not count as done.

  Text formatting in `question`, `options`, `explain` and `explanations`:
  `backticks` become inline code. Nothing else is interpreted: $…$ stays as
  typed, so write math in words or as code (`w = w - lr * dw`).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import Button from './Button.svelte';
  import { isDone, lessonIdOf, markDone, onProgress } from './exercises/progress';

  interface Props {
    /** The question. */
    question: string;
    /** The choices, in the order shown. Two to six work well. */
    options: string[];
    /** Index of the correct option in `options` (from 0). */
    answer: number;
    /** Why the answer is right. Shown once the question is solved or revealed. */
    explain: string;
    /** Optional feedback per option, same order as `options`; shown when that option is checked and wrong. */
    explanations?: string[];
    /** Unique on the page. When given, the answered state is kept for the browser session, and solving it is saved as done for the lesson. */
    id?: string;
  }

  let { question, options, answer, explain, explanations, id }: Props = $props();

  if (!Number.isInteger(answer) || answer < 0 || answer >= options.length) {
    throw new Error(
      `Quiz${id ? ` "${id}"` : ''}: answer={${answer}} is not an index of options (0 to ${options.length - 1}).`,
    );
  }

  const uid = $props.id();
  const LETTERS = 'ABCDEFGHIJ';

  /** The option the learner has picked. */
  let selected = $state<number | null>(null);
  /** The option whose verdict is on show (set by Check). */
  let checked = $state<number | null>(null);
  /** Options already checked and found wrong. */
  let wrong = $state<number[]>([]);
  /** The learner asked to see the answer. */
  let revealed = $state(false);
  /** The saved record says this quiz was solved, now or on an earlier visit. */
  let done = $state(false);
  let root = $state<HTMLElement | null>(null);

  const solved = $derived(checked === answer);
  const locked = $derived(solved || revealed);
  const missed = $derived(checked !== null && checked !== answer);

  type Part = { code: boolean; text: string };
  /** Splits "use `lr`" into text and code parts. No HTML is ever injected. */
  function parts(text: string): Part[] {
    return text
      .split(/(`[^`]+`)/g)
      .filter((s) => s !== '')
      .map((s) =>
        s.length > 2 && s.startsWith('`') && s.endsWith('`')
          ? { code: true, text: s.slice(1, -1) }
          : { code: false, text: s },
      );
  }

  const storageKey = $derived(id ? `aio-quiz:${id}` : null);

  function save() {
    if (!storageKey) return;
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({ selected, checked, wrong, revealed }));
    } catch {
      // Storage may be unavailable (private mode): the quiz still works.
    }
  }

  /** Brings back what the learner did in this tab. False when there is nothing to bring back. */
  function restore(): boolean {
    if (!storageKey) return false;
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (!raw) return false;
      const saved = JSON.parse(raw) as Record<string, unknown>;
      const index = (v: unknown): number | null =>
        typeof v === 'number' && Number.isInteger(v) && v >= 0 && v < options.length ? v : null;
      selected = index(saved.selected);
      checked = index(saved.checked);
      wrong = Array.isArray(saved.wrong)
        ? saved.wrong.filter((v): v is number => index(v) !== null)
        : [];
      revealed = saved.revealed === true;
      return true;
    } catch {
      // A broken entry is ignored.
      return false;
    }
  }

  onMount(() => {
    const restored = restore();
    if (!id) return;
    const lessonId = lessonIdOf(root);
    done = isDone(lessonId, id);
    // Solved on an earlier visit and untouched in this tab: show it solved.
    if (done && !restored) {
      selected = answer;
      checked = answer;
    }
    return onProgress(() => {
      if (id) done = isDone(lessonId, id);
    });
  });

  // Solving (not revealing) is what counts as done for the lesson.
  $effect(() => {
    if (solved && id && root) {
      markDone(lessonIdOf(root), id);
      done = true;
    }
  });

  function pick(i: number) {
    if (locked) return;
    selected = i;
    if (checked !== i) checked = null;
    save();
  }

  function check(event?: Event) {
    event?.preventDefault();
    if (selected === null || locked) return;
    checked = selected;
    if (selected !== answer && !wrong.includes(selected)) wrong = [...wrong, selected];
    save();
  }

  function reveal() {
    revealed = true;
    selected = answer;
    checked = null;
    save();
  }

  function retry() {
    selected = null;
    checked = null;
    wrong = [];
    revealed = false;
    save();
  }
</script>

{#snippet rich(text: string)}
  {#each parts(text) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

{#snippet tick()}
  <svg class="icon is-right" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
    <circle cx="8" cy="8" r="7" fill="currentColor" />
    <path
      d="M4.6 8.3 7 10.6l4.4-5"
      fill="none"
      stroke="var(--surface)"
      stroke-width="1.75"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
  </svg>
{/snippet}

{#snippet cross()}
  <svg class="icon is-wrong" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
    <rect x="1" y="1" width="14" height="14" rx="2" fill="currentColor" />
    <path
      d="m5 5 6 6m0-6-6 6"
      fill="none"
      stroke="var(--surface)"
      stroke-width="1.75"
      stroke-linecap="round"
    />
  </svg>
{/snippet}

<form
  class="quiz"
  bind:this={root}
  data-quiz={id}
  data-exercise={id}
  data-done={done ? '' : undefined}
  data-state={solved ? 'correct' : revealed ? 'revealed' : missed ? 'incorrect' : 'open'}
  onsubmit={check}
>
  <fieldset disabled={locked}>
    <legend>
      <span class="kind">
        <svg class="mark" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
          <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" stroke-width="1.5" />
          <circle cx="6" cy="6" r="1.5" fill="currentColor" />
        </svg>
        Check yourself
        {#if done}
          <span class="done">
            <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
              <path
                d="M2.5 6.4 5 8.8l4.5-5.4"
                fill="none"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            done
          </span>
        {/if}
      </span>
      <span class="question">{@render rich(question)}</span>
    </legend>

    <div class="options">
      {#each options as option, i (i)}
        {@const isRight = (solved || revealed) && i === answer}
        {@const isWrong = wrong.includes(i)}
        <label
          class="option"
          class:is-selected={selected === i}
          class:is-right={isRight}
          class:is-wrong={isWrong}
        >
          <input
            type="radio"
            name={uid}
            value={i}
            checked={selected === i}
            onchange={() => pick(i)}
          />
          <span class="letter" aria-hidden="true">{LETTERS[i] ?? i + 1}</span>
          <span class="text">{@render rich(option)}</span>
          {#if isRight}
            <span class="verdict">{@render tick()}<span>correct</span></span>
          {:else if isWrong}
            <span class="verdict">{@render cross()}<span>not this one</span></span>
          {/if}
        </label>
      {/each}
    </div>
  </fieldset>

  <div class="actions">
    {#if locked}
      <Button variant="quiet" onclick={retry}>Try again</Button>
    {:else}
      <Button type="submit" disabled={selected === null || checked === selected}>Check</Button>
      {#if wrong.length > 0}
        <Button variant="quiet" onclick={reveal}>Show the answer</Button>
      {/if}
    {/if}
  </div>

  <div class="feedback" aria-live="polite">
    {#if solved}
      <p class="result">{@render tick()}<strong>Correct.</strong></p>
      <p>{@render rich(explain)}</p>
    {:else if revealed}
      <p class="result"><strong>The answer is {LETTERS[answer] ?? answer + 1}.</strong></p>
      <p>{@render rich(explain)}</p>
    {:else if missed && checked !== null}
      <p class="result">{@render cross()}<strong>Not quite.</strong></p>
      <p>
        {#if explanations?.[checked]}
          {@render rich(explanations[checked])}
        {:else}
          Have another look and pick a different option.
        {/if}
      </p>
    {/if}
  </div>
</form>

<style>
  .quiz {
    max-width: var(--w-text);
    margin: var(--sp-6) auto;
    padding-block: var(--sp-4);
    border-top: 2px solid var(--line-strong);
    border-bottom: 1px solid var(--line-strong);
    font-family: var(--font-body);
    font-size: 1rem;
    line-height: 1.5;
    color: var(--text);
  }
  fieldset {
    margin: 0;
    padding: 0;
    border: 0;
    min-width: 0;
  }
  legend {
    display: block;
    width: 100%;
    padding: 0;
  }
  .kind {
    display: flex;
    align-items: center;
    gap: 0.55em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.3;
    color: var(--text-2);
  }
  .mark {
    flex: none;
    color: var(--text);
  }
  .done {
    display: inline-flex;
    align-items: center;
    gap: 0.35em;
    margin-left: auto;
    color: var(--text-2);
  }
  .question {
    display: block;
    margin-top: var(--sp-2);
    font-family: var(--font-display);
    font-size: var(--fs-3);
    font-weight: 560;
    line-height: 1.25;
    letter-spacing: -0.008em;
    font-variation-settings:
      'opsz' 24,
      'SOFT' 30,
      'WONK' 0;
    text-wrap: balance;
  }
  .question :global(code),
  .text :global(code),
  .feedback :global(code) {
    font-size: 0.86em;
    background: var(--surface-sunk);
    padding: 0.1em 0.35em;
    border-radius: var(--r-chip);
  }

  .options {
    margin-top: var(--sp-4);
    border-bottom: 1px solid var(--line);
  }
  .option {
    position: relative;
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-height: 3.25rem;
    padding: var(--sp-2) var(--sp-2);
    border-top: 1px solid var(--line);
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  fieldset:not(:disabled) .option:hover {
    background: color-mix(in oklab, var(--text) 6%, transparent);
  }
  fieldset:disabled .option {
    cursor: default;
  }
  /* The real radio stays in place (keyboard, screen readers) but is not drawn. */
  input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    opacity: 0;
    cursor: inherit;
  }
  .option:has(input:focus-visible) {
    outline: var(--focus);
    outline-offset: -2px;
    border-radius: var(--r-page);
  }
  .letter {
    flex: none;
    display: grid;
    place-items: center;
    width: 1.75rem;
    height: 1.75rem;
    border: 1.5px solid var(--text-2);
    border-radius: 50%;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    line-height: 1;
    color: var(--text-2);
    transition:
      background var(--t-fast) var(--ease),
      color var(--t-fast) var(--ease);
  }
  .is-selected .letter {
    background: var(--text);
    border-color: var(--text);
    color: var(--surface);
  }
  .text {
    flex: 1 1 auto;
    min-width: 0;
    padding-block: var(--sp-1);
  }
  .is-wrong:not(.is-selected) .text {
    color: var(--text-2);
  }
  .is-right .text {
    font-weight: 600;
  }
  .verdict {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }
  .icon {
    flex: none;
  }
  /* Hue only on the small marks; the words carry the verdict. */
  .icon.is-right {
    color: var(--c-prob);
  }
  .icon.is-wrong {
    color: var(--c-grad);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3);
    margin-top: var(--sp-4);
  }
  .actions :global(.button) {
    min-height: 2.75rem;
    padding-inline: 1.1rem;
  }

  .feedback:not(:empty) {
    margin-top: var(--sp-4);
  }
  .feedback p + p {
    margin-top: var(--sp-1);
  }
  .result {
    display: flex;
    align-items: center;
    gap: 0.5em;
  }

  @media (max-width: 26rem) {
    .verdict span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
  }
</style>
