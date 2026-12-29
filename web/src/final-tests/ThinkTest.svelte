<!--
  ThinkTest: open problems on paper. You write your own answer first. Only then can you open a
  worked one, tick what yours also mentions, and read the trap. Hints open one at a time.
  Nothing is graded, because nothing here can read an answer, and nothing leaves the browser.

    <ThinkTest client:load problems={problems} />

  What is remembered, and how, is in think-store.ts.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import Button from '@kit/Button.svelte';
  import type { ThinkProblem } from './types';
  import {
    MIN_WORDS,
    canCompare,
    countWords,
    emptyThink,
    readThink,
    writeThink,
    type ThinkState,
  } from './think-store';

  interface Props {
    /** The problems, with the lessons to review already turned into links. */
    problems: (Omit<ThinkProblem, 'lessons'> & { lessons: { title: string; href: string }[] })[];
  }
  let { problems }: Props = $props();

  const uid = $props.id();
  let saved = $state<ThinkState>(emptyThink());
  /** False until storage has been read, so the first render never overwrites it. */
  let ready = $state(false);
  let clearing = $state(false);
  let note = $state('');

  const opened = $derived(problems.filter((p) => saved.done.includes(p.id)).length);
  const anything = $derived(
    saved.done.length > 0 ||
      Object.values(saved.text).some((text) => text.trim() !== '') ||
      Object.values(saved.hints).some((count) => count > 0),
  );

  onMount(() => {
    // Text typed before the page was ready is newer than what was saved.
    const typed = { ...saved.text };
    saved = readThink();
    Object.assign(saved.text, typed);
    ready = true;
  });

  $effect(() => {
    const state = $state.snapshot(saved);
    if (ready) writeThink(state);
  });

  /** Moves the focus to something that has just appeared, so the keyboard continues there. */
  async function goTo(id: string) {
    await tick();
    document.getElementById(id)?.focus();
  }

  function hint(p: (typeof problems)[number]) {
    const next = (saved.hints[p.id] ?? 0) + 1;
    if (next > p.hints.length) return;
    saved.hints[p.id] = next;
    void goTo(`${uid}-${p.id}-hint-${next}`);
  }

  function compare(p: (typeof problems)[number]) {
    saved.done.push(p.id);
    void goTo(`${uid}-${p.id}-worked`);
  }

  function mark(id: string, point: number, on: boolean) {
    const others = (saved.ticks[id] ?? []).filter((i) => i !== point);
    saved.ticks[id] = on ? [...others, point] : others;
  }

  function askClear() {
    clearing = true;
    note = '';
    void goTo(`${uid}-clear-no`);
  }

  function clear(yes: boolean) {
    if (yes) {
      saved = emptyThink();
      note = 'Your answers are deleted.';
    }
    clearing = false;
    void goTo(yes ? `${uid}-top` : `${uid}-clear`);
  }
</script>

<div class="think" data-think data-ready={ready || undefined}>
  <nav id="{uid}-top" tabindex="-1" aria-label="The problems">
    <ol>
      {#each problems as p, i (p.id)}
        <li>
          <span class="n" aria-hidden="true">{i + 1}</span>
          <a href="#{p.id}">{p.title}</a>
          {#if saved.done.includes(p.id)}
            <span class="state">compared</span>
          {:else if saved.text[p.id]?.trim()}
            <span class="state">started</span>
          {/if}
        </li>
      {/each}
    </ol>
  </nav>

  {#each problems as p, i (p.id)}
    {const pid = $derived(`${uid}-${p.id}`)}
    {const text = $derived(saved.text[p.id] ?? '')}
    {const words = $derived(countWords(text))}
    {const hints = $derived(Math.min(saved.hints[p.id] ?? 0, p.hints.length))}
    {const open = $derived(saved.done.includes(p.id))}
    {const allowed = $derived(canCompare(text, hints, p.hints.length))}
    {const ticks = $derived((saved.ticks[p.id] ?? []).filter((t) => t < p.points.length))}
    <section class="problem" id={p.id} aria-labelledby="{pid}-title" data-problem={p.id}>
      <p class="kind">Problem {i + 1} of {problems.length}</p>
      <h2 id="{pid}-title">{p.title}</h2>
      {#each p.situation as paragraph, s (s)}<p class="situation">{paragraph}</p>{/each}
      <p class="task" id="{pid}-task">{p.task}</p>

      <label class="label" for="{pid}-text">Your answer</label>
      <textarea
        id="{pid}-text"
        rows="7"
        aria-describedby="{pid}-task {pid}-gate"
        value={text}
        oninput={(event) => (saved.text[p.id] = event.currentTarget.value)}></textarea>

      {#if hints > 0}
        <ol class="hints" aria-label="Hints">
          {#each p.hints.slice(0, hints) as line, h (h)}
            <li id="{pid}-hint-{h + 1}" tabindex="-1">
              <strong>Hint {h + 1}.</strong>
              {line}
            </li>
          {/each}
        </ol>
      {/if}

      {#if !open}
        <div class="actions">
          <Button disabled={!allowed} aria-describedby="{pid}-gate" onclick={() => compare(p)}>
            Compare with a worked answer
          </Button>
          {#if hints < p.hints.length}
            <Button variant="quiet" onclick={() => hint(p)}>
              Hint {hints + 1} of {p.hints.length}
            </Button>
          {/if}
        </div>
      {/if}
      <p class="gate" id="{pid}-gate">
        {#if open}
          {words === 1 ? '1 word' : `${words} words`}, saved in this browser. You can still change
          your answer.
        {:else if allowed}
          {words === 1 ? '1 word' : `${words} words`}, saved in this browser.
        {:else}
          Write at least {MIN_WORDS} words first ({words} so far), or open every hint. A wrong first guess
          teaches you more than reading the answer.
        {/if}
      </p>

      {#if open}
        <div class="worked">
          <h3 id="{pid}-worked" tabindex="-1">One way to answer</h3>
          {#each p.answer as paragraph, a (a)}<p>{paragraph}</p>{/each}
          <fieldset>
            <legend>Which of these does your answer mention?</legend>
            {#each p.points as point, t (t)}
              <label class="point">
                <input
                  type="checkbox"
                  checked={ticks.includes(t)}
                  onchange={(event) => mark(p.id, t, event.currentTarget.checked)}
                />
                <span>{point}</span>
              </label>
            {/each}
          </fieldset>
          <p class="count" role="status">
            {ticks.length} of {p.points.length}.
            {#if ticks.length === p.points.length}
              All of them. If you found something that is not on the list, even better.
            {:else if ticks.length > 0}
              The ones you left open are what to think about next.
            {/if}
          </p>
          <p><strong>The common trap.</strong> {p.trap}</p>
          <p class="review">
            To go back to:
            {#each p.lessons as lesson, l (lesson.href)}{l > 0 ? ', ' : ' '}<a href={lesson.href}>
                {lesson.title}
              </a>{/each}.
          </p>
        </div>
      {/if}
    </section>
  {/each}

  <div class="foot">
    <p>
      You have compared {opened} of {problems.length}. There is no score: only you have read your
      answers.
    </p>
    {#if clearing}
      <div class="actions">
        <span>Delete everything you wrote here?</span>
        <Button onclick={() => clear(true)}>Yes, delete</Button>
        <Button variant="quiet" id="{uid}-clear-no" onclick={() => clear(false)}>Cancel</Button>
      </div>
    {:else if anything}
      <Button variant="quiet" id="{uid}-clear" onclick={askClear}>Delete my answers</Button>
    {/if}
    <p role="status">{note}</p>
  </div>
</div>

<style>
  .think {
    font-family: var(--font-body);
    font-size: 1rem;
    line-height: 1.55;
    color: var(--text);
  }
  p,
  h2,
  h3 {
    margin: 0;
  }

  nav ol {
    list-style: none;
    margin: 0;
    padding: 0;
    border-top: 1px solid var(--line-strong);
  }
  nav li {
    display: flex;
    align-items: baseline;
    gap: var(--sp-3);
    padding-block: var(--sp-2);
    border-bottom: 1px solid var(--line);
  }
  nav a {
    flex: 1;
    color: var(--text);
  }
  .n,
  .state,
  .kind,
  .gate,
  .count,
  .label,
  .hints strong {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  .n,
  .state,
  .kind,
  .gate,
  .count {
    color: var(--text-2);
  }

  .problem {
    display: grid;
    gap: var(--sp-4);
    margin-top: var(--sp-8);
    padding-top: var(--sp-5);
    border-top: 1px solid var(--line-strong);
    scroll-margin-top: var(--sp-4);
  }
  .problem > * {
    min-width: 0;
  }
  h2 {
    font-size: var(--fs-5);
    text-wrap: balance;
  }
  .kind + h2 {
    margin-top: calc(-1 * var(--sp-2));
  }
  h3 {
    font-size: var(--fs-4);
  }
  .task {
    font-weight: 600;
  }

  .label {
    margin-top: var(--sp-2);
    margin-bottom: calc(-1 * var(--sp-2));
  }
  textarea {
    width: 100%;
    padding: var(--sp-3) var(--sp-4);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-page);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    resize: vertical;
  }
  :focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3);
  }
  .hints {
    display: grid;
    gap: var(--sp-3);
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .worked {
    display: grid;
    gap: var(--sp-4);
    margin-top: var(--sp-3);
    padding-top: var(--sp-5);
    border-top: 1px solid var(--line);
  }
  fieldset {
    display: grid;
    min-width: 0;
    margin: 0;
    padding: 0;
    border: 0;
  }
  legend {
    padding: 0 0 var(--sp-2);
    font-weight: 600;
  }
  .point {
    display: flex;
    align-items: baseline;
    gap: var(--sp-3);
    padding-block: var(--sp-2);
    border-bottom: 1px solid var(--line);
    cursor: pointer;
  }
  .point input {
    flex: none;
    width: 1.05rem;
    height: 1.05rem;
    margin: 0;
    accent-color: var(--text);
    transform: translateY(0.15em);
  }
  .review {
    color: var(--text-2);
  }

  .foot {
    display: grid;
    justify-items: start;
    gap: var(--sp-4);
    margin-top: var(--sp-8);
    padding-top: var(--sp-5);
    border-top: 1px solid var(--line-strong);
  }
</style>
