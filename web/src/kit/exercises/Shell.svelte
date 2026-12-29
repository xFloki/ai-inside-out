<!--
  Shell: the shared frame of every exercise set on paper (Predict, OrderSteps, FillCode).
  It draws the label line, the question, the body, the actions and the feedback, and it
  owns the link to saved progress: when `solved` turns true the exercise is marked done
  for its lesson, and a "done" mark stays on later visits.

  Not used directly in lessons. A new exercise type looks like this:

    <Shell {id} kind="Predict" {question} solved={committed} status={committed ? 'correct' : 'open'}>
      …inputs…
      {#snippet actions()} <Button onclick={check}>Check</Button> {/snippet}
      {#snippet feedback()} {#if committed}<p>…</p>{/if} {/snippet}
    </Shell>

  `question` takes `backticks` for inline code. Use the `tick` and `cross` snippets
  exported from marks.svelte for verdict marks, so every exercise speaks the same way.
-->
<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { isDone, lessonIdOf, markDone, onProgress } from './progress';
  import { richParts } from './rich';

  interface Props {
    /** Unique on the page; the key under which completion is saved. Lowercase, digits, dashes. */
    id: string;
    /** The label line: what kind of exercise this is, e.g. "Predict" or "Put in order". */
    kind: string;
    /** The question or task. */
    question: string;
    /** Turns true when the learner has completed the exercise. Saved for the lesson. */
    solved?: boolean;
    /** Current state, exposed as `data-state` for styling and tests. */
    status?: 'open' | 'correct' | 'incorrect' | 'revealed';
    /** True once the saved record says this exercise was completed (now or on an earlier visit). */
    done?: boolean;
    /** The inputs. */
    children: Snippet;
    /** Buttons under the inputs. */
    actions?: Snippet;
    /** Verdict and explanation; announced politely to screen readers. */
    feedback?: Snippet;
  }

  let {
    id,
    kind,
    question,
    solved = false,
    status = 'open',
    done = $bindable(false),
    children,
    actions,
    feedback,
  }: Props = $props();

  let root = $state<HTMLElement | null>(null);
  let lessonId = $state<string | null>(null);

  onMount(() => {
    lessonId = lessonIdOf(root);
    done = isDone(lessonId, id);
    return onProgress(() => {
      if (lessonId) done = isDone(lessonId, id);
    });
  });

  $effect(() => {
    if (solved && lessonId) {
      markDone(lessonId, id);
      done = true;
    }
  });
</script>

<section
  class="exercise-shell"
  bind:this={root}
  data-exercise={id}
  data-state={status}
  data-done={done ? '' : undefined}
  aria-labelledby="{id}-q"
>
  <p class="kind">
    <svg class="mark" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
      <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" stroke-width="1.5" />
      <circle cx="6" cy="6" r="1.5" fill="currentColor" />
    </svg>
    <span>{kind}</span>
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
  </p>
  <h3 class="question" id="{id}-q">
    {#each richParts(question) as part, i (i)}{#if part.code}<code>
          {part.text}
        </code>{:else}{part.text}{/if}{/each}
  </h3>

  <div class="body">{@render children()}</div>

  {#if actions}
    <div class="actions">{@render actions()}</div>
  {/if}

  {#if feedback}
    <div class="feedback" aria-live="polite">{@render feedback()}</div>
  {/if}
</section>

<style>
  .exercise-shell {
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
  .kind {
    display: flex;
    align-items: center;
    gap: 0.55em;
    margin: 0;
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
    text-wrap: balance;
  }
  .exercise-shell :global(code) {
    font-size: 0.86em;
    background: var(--surface-sunk);
    padding: 0.1em 0.35em;
    border-radius: var(--r-chip);
  }
  .body {
    margin-top: var(--sp-4);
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
  /* Nothing visible inside (empty, or only a hidden reveal): no gap. */
  .feedback:has(> :global(:not([hidden]))) {
    margin-top: var(--sp-4);
  }
  .feedback :global(p) {
    margin: 0;
  }
  .feedback :global(p + p) {
    margin-top: var(--sp-1);
  }
  .feedback :global(.result) {
    display: flex;
    align-items: center;
    gap: 0.5em;
  }
</style>
