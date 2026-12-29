<!--
  ModuleTest: the test at the end of a module, set on paper in the reading column.

  Used by src/pages/[module]/test.astro (it needs a client directive), and by the final tests
  through src/final-tests/FinalTest.svelte:

    <ModuleTest client:load
      moduleId="m01_learning_from_data"
      questions={await getModuleQuestions('m01_learning_from_data')}
      nextHref={moduleHref('m02_neural_networks')} nextTitle="Module 2, Neural networks"
      courseHref={href('/') + '#course'}
    />

  The learner answers every question, then presses "Check my answers". Nothing is marked
  before that. After checking, each question says right or not right, explains why, and names
  the lesson it comes from (with a link to review it when the answer was wrong). The best
  score is kept in this browser (progress.ts); a test passes at 70%.

  Questions come from the lessons' questions.ts files (see questions.ts for the format).
  `backticks` in any text become inline code; nothing else is interpreted.
-->
<script lang="ts">
  import { onMount, tick, type Snippet } from 'svelte';
  import Button from '../Button.svelte';
  import Marks from './Marks.svelte';
  import {
    blankAnswer,
    hasPassed,
    isAnswered,
    isRight,
    isUnreadable,
    moveItem,
    scoreLine,
    showNumber,
    unansweredLine,
    type Answer,
    type ModuleQuestion,
  } from './module-test';
  import {
    onProgress,
    readProgress,
    saveTestResult,
    testPassed,
    type TestResult,
  } from './progress';
  import { richParts } from './rich';

  interface Props {
    /** The module, e.g. "m01_learning_from_data": the key the best score is saved under. */
    moduleId: string;
    /** Every question of the test, in lesson order, from `getModuleQuestions`. */
    questions: ModuleQuestion[];
    /** Where "Next" goes after a pass: the next module that has lessons. Omit for the last one. */
    nextHref?: string;
    /** The words after "Next: ", e.g. "Module 2, Neural networks". */
    nextTitle?: string;
    /** Link to the course map, offered after a pass when there is no next module. */
    courseHref: string;
    /** Drawn between a question and its answers, e.g. a chart the question is about. */
    figure?: Snippet<[item: ModuleQuestion, index: number]>;
  }

  let { moduleId, questions, nextHref, nextTitle, courseHref, figure }: Props = $props();

  const uid = $props.id();
  const LETTERS = 'ABCDEFGHIJ';

  function blank(): Answer[] {
    return questions.map(blankAnswer);
  }

  let answers = $state<Answer[]>(blank());
  /** True between "Check my answers" and "Try again": answers are locked and marked. */
  let checked = $state(false);
  /** The saved best score. Read after mount, so the server render never depends on storage. */
  let best = $state<TestResult | null>(null);
  /** Spoken (not shown) after a step of an order question moves. */
  let moveNote = $state('');

  let top = $state<HTMLElement | null>(null);
  let rows = $state<(HTMLElement | null)[]>([]);

  const total = $derived(questions.length);
  const verdicts = $derived(questions.map((item, i) => isRight(item.question, answers[i])));
  const score = $derived(verdicts.filter(Boolean).length);
  const passed = $derived(hasPassed(score, total));
  const firstOpen = $derived(answers.findIndex((answer) => !isAnswered(answer)));
  const unanswered = $derived(answers.filter((answer) => !isAnswered(answer)).length);

  function readBest() {
    best = readProgress().tests[moduleId] ?? null;
  }

  onMount(() => {
    readBest();
    return onProgress(readBest);
  });

  function pick(i: number, option: number) {
    if (!checked) answers[i] = { type: 'choice', picked: option };
  }

  function type(i: number, text: string) {
    if (!checked) answers[i] = { type: 'number', text };
  }

  /** Backticks removed, for labels read by a screen reader. */
  function plain(text: string): string {
    return richParts(text)
      .map((part) => part.text)
      .join('');
  }

  async function move(i: number, row: number, by: -1 | 1, event: MouseEvent) {
    const answer = answers[i];
    const question = questions[i].question;
    if (checked || answer.type !== 'order' || question.type !== 'order') return;
    const to = row + by;
    if (to < 0 || to >= answer.order.length) return;
    const button = event.currentTarget as HTMLButtonElement;
    const step = question.items[answer.order[row]];
    answers[i] = { type: 'order', order: moveItem(answer.order, row, to), moved: true };
    moveNote = `${plain(step)}: now step ${to + 1} of ${answer.order.length}.`;
    // The row moved in the page. Keep the focus on it; at either end of the list the pressed
    // button is now disabled, so the focus goes to the other one.
    await tick();
    const target = button.disabled
      ? button.parentElement?.querySelector<HTMLButtonElement>('button:not(:disabled)')
      : button;
    target?.focus();
  }

  async function toTop() {
    await tick();
    top?.focus({ preventScroll: true });
    top?.scrollIntoView({ block: 'start' });
  }

  function check() {
    if (checked || unanswered > 0) return;
    checked = true;
    saveTestResult(moduleId, score, total);
    readBest();
    void toTop();
  }

  function retry() {
    answers = blank();
    checked = false;
    moveNote = '';
    void toTop();
  }

  function goToFirstOpen() {
    const row = rows[firstOpen];
    row?.querySelector<HTMLElement>('input:not(:disabled), button:not(:disabled)')?.focus();
    row?.scrollIntoView({ block: 'start' });
  }
</script>

{#snippet rich(text: string)}
  {#each richParts(text) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

{#snippet bestLine()}
  {#if best}
    <p class="best">
      Your best: {best.best} of {best.total}{testPassed(best) ? ', passed' : ''}.
    </p>
  {/if}
{/snippet}

{#snippet afterActions()}
  <div class="actions">
    {#if passed}
      {#if nextHref}
        <a class="go" href={nextHref}>Next: {nextTitle ?? 'the next module'}</a>
      {:else}
        <a class="go" href={courseHref}>Back to the course</a>
      {/if}
      <Button variant="quiet" onclick={retry}>Try again</Button>
    {:else}
      <Button onclick={retry}>Try again</Button>
    {/if}
  </div>
{/snippet}

<section
  class="module-test"
  data-test={moduleId}
  data-state={checked ? (passed ? 'passed' : 'failed') : 'open'}
  aria-label="Test questions"
>
  <div
    class="top"
    bind:this={top}
    tabindex="-1"
    role="group"
    aria-label={checked ? 'Your result' : 'Start of the test'}
  >
    <p class="score" role="status">
      {#if checked}
        {#if passed}<Marks kind="right" size={22} />{/if}
        <span>{scoreLine(score, total)}</span>
      {/if}
    </p>
    {#if checked}
      {@render bestLine()}
      {@render afterActions()}
    {/if}
  </div>

  <ol class="questions" role="list">
    {#each questions as item, i (item.key)}
      {const q = $derived(item.question)}
      {const answer = $derived(answers[i])}
      {const qid = $derived(`${uid}-q${i}`)}
      <li
        class="q"
        bind:this={rows[i]}
        data-question={item.key}
        data-type={q.type}
        data-verdict={checked ? (verdicts[i] ? 'right' : 'wrong') : undefined}
      >
        <p class="kind">
          <svg class="mark" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
            <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" stroke-width="1.5" />
            <circle cx="6" cy="6" r="1.5" fill="currentColor" />
          </svg>
          <span>Question {i + 1} of {total}</span>
          {#if checked}
            <span class="verdict">
              <Marks kind={verdicts[i] ? 'right' : 'wrong'} />
              <strong>{verdicts[i] ? 'right' : 'not right'}</strong>
            </span>
          {/if}
        </p>
        <h2 class="question" id={qid}>{@render rich(q.question)}</h2>
        {@render figure?.(item, i)}

        {#if q.type === 'choice' && answer.type === 'choice'}
          <div class="options" role="radiogroup" aria-labelledby={qid}>
            {#each q.options as option, o (o)}
              {const picked = $derived(answer.picked === o)}
              {const showRight = $derived(checked && o === q.answer)}
              {const showWrong = $derived(checked && picked && o !== q.answer)}
              <label
                class={[
                  'option',
                  picked && 'is-selected',
                  showRight && 'is-right',
                  showWrong && 'is-wrong',
                  checked && 'is-locked',
                ]}
              >
                <input
                  type="radio"
                  name={qid}
                  value={o}
                  checked={picked}
                  disabled={checked}
                  onchange={() => pick(i, o)}
                />
                <span class="letter" aria-hidden="true">{LETTERS[o] ?? o + 1}</span>
                <span class="text">{@render rich(option)}</span>
                {#if showRight}
                  <span class="tag"><Marks kind="right" /><span>correct</span></span>
                {:else if showWrong}
                  <span class="tag"><Marks kind="wrong" /><span>your answer</span></span>
                {/if}
              </label>
            {/each}
          </div>
        {:else if q.type === 'number' && answer.type === 'number'}
          {const unreadable = $derived(isUnreadable(answer))}
          <div class="number">
            <label for="{qid}-in" id="{qid}-label">Your answer</label>
            <span class="field">
              <input
                id="{qid}-in"
                type="text"
                autocomplete="off"
                autocapitalize="off"
                spellcheck="false"
                size="10"
                value={answer.text}
                disabled={checked}
                aria-labelledby="{qid} {qid}-label"
                aria-describedby={checked ? undefined : `${qid}-note`}
                aria-invalid={unreadable ? 'true' : undefined}
                oninput={(event) => type(i, event.currentTarget.value)}
              />
              {#if q.unit}<span class="unit">{q.unit}</span>{/if}
            </span>
            {#if !checked}
              <p class="note" id="{qid}-note">
                {#if unreadable}That does not read as a number. Type one like 0.5 or −2.{/if}
              </p>
            {/if}
          </div>
        {:else if q.type === 'order' && answer.type === 'order'}
          <ol class="order" role="list" aria-labelledby={qid}>
            {#each answer.order as itemIndex, row (itemIndex)}
              {const step = $derived(q.items[itemIndex])}
              <li class="step">
                <span class="pos" aria-hidden="true">{row + 1}</span>
                <span class="text">{@render rich(step)}</span>
                {#if !checked}
                  <span class="moves">
                    <button
                      type="button"
                      class="move"
                      disabled={row === 0}
                      aria-label="Move up: {plain(step)}"
                      onclick={(event) => move(i, row, -1, event)}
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
                      class="move"
                      disabled={row === answer.order.length - 1}
                      aria-label="Move down: {plain(step)}"
                      onclick={(event) => move(i, row, 1, event)}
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
                {/if}
              </li>
            {/each}
          </ol>
          {#if !checked}
            <p class="note">Use the arrows to move a step up or down.</p>
          {/if}
        {/if}

        {#if checked}
          <div class="feedback">
            {#if !verdicts[i] && q.type === 'number'}
              <p>
                <strong>
                  The answer is {showNumber(q.answer)}{q.unit ? ` ${q.unit}` : ''}.
                </strong>
              </p>
            {:else if !verdicts[i] && q.type === 'order'}
              <p><strong>The right order:</strong></p>
              <ol class="right-order">
                {#each q.items as step, s (s)}
                  <li>{@render rich(step)}</li>
                {/each}
              </ol>
            {/if}
            <p>{@render rich(q.explain)}</p>
            <p class="source">
              {#if verdicts[i]}
                From the lesson “{item.lessonTitle}”
              {:else}
                <a href={item.lessonHref}>Review: {item.lessonTitle}</a>
              {/if}
            </p>
          </div>
        {/if}
      </li>
    {/each}
  </ol>

  <p class="visually-hidden" aria-live="polite">{moveNote}</p>

  <div class="foot">
    {#if checked}
      {@render afterActions()}
    {:else}
      <div class="actions">
        <Button onclick={check} disabled={unanswered > 0}>Check my answers</Button>
        {#if unanswered > 0 && unanswered < total}
          <Button variant="quiet" onclick={goToFirstOpen}>Go to question {firstOpen + 1}</Button>
        {/if}
      </div>
      <p class="left">{unansweredLine(unanswered, total)}</p>
    {/if}
    {@render bestLine()}
  </div>
</section>

<style>
  .module-test {
    font-family: var(--font-body);
    font-size: 1rem;
    line-height: 1.5;
    color: var(--text);
  }
  .module-test :global(code) {
    font-size: 0.86em;
    background: var(--surface-sunk);
    padding: 0.1em 0.35em;
    border-radius: var(--r-chip);
    overflow-wrap: anywhere;
  }
  p {
    margin: 0;
  }

  /* ── The result, above the questions once they are checked ── */
  .top {
    scroll-margin-top: var(--sp-4);
  }
  .top:focus-visible {
    outline: var(--focus);
    outline-offset: var(--sp-2);
  }
  [data-state='open'] .top {
    outline: none;
  }
  [data-state='passed'] .top,
  [data-state='failed'] .top {
    padding-block: var(--sp-5);
    border-top: 2px solid var(--line-strong);
  }
  .score {
    display: flex;
    align-items: center;
    gap: 0.5em;
    font-family: var(--font-display);
    font-size: var(--fs-4);
    font-weight: 560;
    line-height: 1.2;
    letter-spacing: -0.008em;
    font-variation-settings:
      'opsz' 36,
      'SOFT' 30,
      'WONK' 0;
    text-wrap: balance;
  }
  .best {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .top .best {
    margin-top: var(--sp-2);
  }
  .top .actions {
    margin-top: var(--sp-4);
  }

  /* ── Questions ── */
  .questions {
    list-style: none;
    margin: 0;
    padding: 0;
    border-bottom: 1px solid var(--line-strong);
  }
  .q {
    padding-block: var(--sp-5) var(--sp-6);
    border-top: 1px solid var(--line-strong);
    scroll-margin-top: var(--sp-4);
  }
  .kind {
    display: flex;
    align-items: center;
    gap: 0.55em;
    min-height: 1.25rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.3;
    color: var(--text-2);
  }
  .mark {
    flex: none;
    color: var(--text);
  }
  .verdict {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    margin-left: auto;
    color: var(--text);
  }
  .verdict strong {
    font-weight: 600;
  }
  .question {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-display);
    font-size: var(--fs-3);
    font-weight: 560;
    line-height: 1.25;
    letter-spacing: -0.008em;
    font-variation-settings:
      'opsz' 24,
      'SOFT' 30,
      'WONK' 0;
    text-wrap: pretty;
  }
  .note {
    min-height: 1.5em;
    margin-top: var(--sp-2);
    font-size: var(--fs-1);
    color: var(--text-2);
  }

  /* ── Choice: the same rows as Quiz ── */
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
    padding: var(--sp-2);
    border-top: 1px solid var(--line);
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  .option:not(.is-locked):hover {
    background: color-mix(in oklab, var(--text) 6%, transparent);
  }
  .option.is-locked {
    cursor: default;
  }
  /* The real radio stays in place (keyboard, screen readers) but is not drawn. */
  .option input {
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
  .is-locked:not(.is-selected, .is-right) .text {
    color: var(--text-2);
  }
  .is-right .text {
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

  /* ── Number ── */
  .number {
    margin-top: var(--sp-4);
  }
  .number label {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .field {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    margin-top: var(--sp-2);
  }
  .field input {
    width: 11rem;
    max-width: 100%;
    min-height: 2.75rem;
    padding: 0.35rem 0.75rem;
    border: 1px solid var(--text-2);
    border-radius: var(--r-page);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 1rem;
    font-variant-numeric: tabular-nums;
  }
  .field input:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .field input[aria-invalid='true'] {
    border-style: dashed;
    border-color: var(--text);
  }
  .field input:disabled {
    border-color: var(--line);
    opacity: 1;
  }
  .unit {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }

  /* ── Order ── */
  .order {
    list-style: none;
    margin: var(--sp-4) 0 0;
    padding: 0;
    border-bottom: 1px solid var(--line);
  }
  .step {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-height: 3.25rem;
    padding: var(--sp-1) 0 var(--sp-1) var(--sp-2);
    border-top: 1px solid var(--line);
  }
  .pos {
    flex: none;
    width: 1.75rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    text-align: center;
    color: var(--text-2);
  }
  .moves {
    flex: none;
    display: flex;
    gap: var(--sp-1);
  }
  .move {
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    padding: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  .move:hover:not(:disabled) {
    background: color-mix(in oklab, var(--text) 16%, var(--surface-raised));
  }
  .move:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .move:disabled {
    opacity: 0.35;
    cursor: default;
  }

  /* ── After checking ── */
  .feedback {
    margin-top: var(--sp-4);
  }
  .feedback > * + * {
    margin-top: var(--sp-2);
  }
  .right-order {
    margin: var(--sp-2) 0 0;
    padding-left: 1.6em;
  }
  .right-order li::marker {
    font-family: var(--font-mono);
    font-size: 0.85em;
    color: var(--text-3);
  }
  .source {
    font-size: var(--fs-1);
    color: var(--text-2);
  }
  .source a {
    display: inline-flex;
    align-items: center;
    min-height: 2.75rem;
    color: var(--text);
    font-weight: 600;
  }

  /* ── Actions ── */
  .foot {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-5);
    padding-top: var(--sp-5);
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3);
  }
  .actions :global(.button),
  .go {
    min-height: 2.75rem;
    padding: 0.3rem 1.1rem;
  }
  .actions :global(.button) {
    white-space: normal;
    text-align: left;
  }
  /* A link that is the main action looks like the solid Button. */
  .go {
    display: inline-flex;
    align-items: center;
    border: 1px solid var(--text);
    border-radius: var(--r-ctl);
    background: var(--text);
    color: var(--surface);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    line-height: 1.2;
    text-decoration: none;
    transition: background var(--t-fast) var(--ease);
  }
  .go:hover {
    background: color-mix(in oklab, var(--text) 85%, var(--surface));
  }
  .left {
    font-size: var(--fs-1);
    color: var(--text-2);
  }
  .foot .best {
    margin-left: auto;
  }

  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }

  @media (max-width: 26rem) {
    .tag span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
    .step {
      gap: var(--sp-2);
      padding-left: 0;
    }
    .foot .best {
      margin-left: 0;
      flex-basis: 100%;
    }
  }
</style>
