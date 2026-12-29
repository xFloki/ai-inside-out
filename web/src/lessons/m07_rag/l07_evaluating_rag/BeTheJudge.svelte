<!--
  BeTheJudge: eight answers, each next to the excerpt that should support it. The learner
  gives a verdict, then sees the verdict of the judge model, which also read the other
  excerpts of the prompt.

    <BeTheJudge client:visible />
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Button, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, judgeItems, type EvalData, type JudgeItem } from './evaluation';

  let items = $state<JudgeItem[]>([]);
  let caught = $state(0);
  let planted = $state(0);
  let failed = $state('');
  let round = $state(0);
  let verdicts = $state<(boolean | null)[]>([]);

  onMount(() => {
    loadData<EvalData>(LESSON, 'eval')
      .then((data) => {
        items = judgeItems(data);
        verdicts = items.map(() => null);
        planted = data.judge_check.length;
        caught = data.judge_check.filter((p) => p.caught).length;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const item = $derived(items[round] ?? null);
  const mine = $derived(verdicts[round] ?? null);
  const judged = $derived(verdicts.filter((v) => v !== null).length);
  const myRight = $derived(items.filter((it, i) => verdicts[i] === it.supported).length);
  const judgeRight = $derived(
    items.filter((it, i) => verdicts[i] !== null && it.judge === it.supported).length,
  );

  const word = (supported: boolean) => (supported ? 'supported' : 'not supported');

  let buttons = $state<HTMLElement | null>(null);

  /** The pressed button disappears, so keyboard focus moves to the one that takes its place. */
  async function thenFocus(change: () => void) {
    change();
    await tick();
    buttons?.querySelector('button')?.focus({ preventScroll: true });
  }

  function decide(supported: boolean) {
    if (mine === null) verdicts[round] = supported;
  }

  function reset() {
    round = 0;
    verdicts = items.map(() => null);
  }
</script>

<Piece
  id="be-the-judge"
  title="Be the judge"
  data="real"
  prompt="Read the excerpt, then the answer. Does the excerpt say it? Decide, and compare with the model."
  source="lessons/m07_rag/l07_evaluating_rag/judge.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !item}
    <p class="status">Loading…</p>
  {:else}
    <div class="round">
      <ol class="track" aria-label="Rounds">
        {#each items as it, i (i)}
          {@const v = verdicts[i]}
          <li>
            <button
              type="button"
              class="dot"
              class:is-current={i === round}
              class:is-right={v !== null && v === it.supported}
              class:is-wrong={v !== null && v !== it.supported}
              aria-label={`Round ${i + 1}${v === null ? '' : v === it.supported ? ', you were right' : ', you were wrong'}`}
              aria-current={i === round ? 'step' : undefined}
              onclick={() => (round = i)}
            >
              {i + 1}
            </button>
          </li>
        {/each}
      </ol>

      <div>
        <p class="tag">Question</p>
        <p class="question">{item.question}</p>
      </div>
      <div class="pair">
        <div>
          <p class="tag">The excerpt with the evidence</p>
          <p class="text is-excerpt">{item.excerpt}</p>
        </div>
        <div>
          <p class="tag">Answer to check</p>
          <p class="text is-answer">{item.answer}</p>
        </div>
      </div>

      <div class="verdict" aria-live="polite">
        {#if mine === null}
          <p class="wait">Does the excerpt support everything the answer says?</p>
        {:else}
          <p>
            You said <strong>{word(mine)}</strong>. The judge model said
            <strong>{word(item.judge)}</strong>. The right verdict is
            <strong>{word(item.supported)}</strong>{#if item.judge !== item.supported}, so the judge
              got this one wrong{/if}. (In most rounds it also read two more excerpts, without
            evidence.)
          </p>
          {#if judged === items.length}
            <p class="note">
              These eight were picked so that the judge fails on half. Over all {planted} invented answers
              it catches {caught}.
            </p>
          {/if}
        {/if}
      </div>
    </div>
  {/if}

  {#snippet readout()}
    <Readout label="Right verdicts, you" value={judged ? `${myRight} of ${judged}` : '–'} />
    <Readout
      label="Right verdicts, judge model"
      value={judged ? `${judgeRight} of ${judged}` : '–'}
      kind="prob"
    />
  {/snippet}

  {#snippet controls()}
    <div class="buttons" bind:this={buttons}>
      {#if mine === null}
        <Button onclick={() => thenFocus(() => decide(true))} disabled={!item}>Supported</Button>
        <Button onclick={() => thenFocus(() => decide(false))} disabled={!item}>
          Not supported
        </Button>
      {:else if round < items.length - 1}
        <Button onclick={() => thenFocus(() => (round += 1))}>Next answer</Button>
      {:else}
        <Button variant="quiet" onclick={() => thenFocus(reset)}>Start again</Button>
      {/if}
    </div>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .buttons {
    display: contents;
  }
  .round {
    display: grid;
    gap: var(--sp-4);
    min-width: 0;
  }
  .track {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .track li {
    margin: 0;
  }
  .dot {
    display: grid;
    place-items: center;
    width: 2rem;
    height: 2rem;
    padding: 0;
    font: inherit;
    color: var(--text-2);
    background: none;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .dot.is-current {
    color: var(--text);
    border-color: var(--text);
  }
  .dot.is-right {
    background: color-mix(in oklab, var(--c-prob) 25%, transparent);
  }
  .dot.is-wrong {
    background: color-mix(in oklab, var(--c-grad) 30%, transparent);
    text-decoration: line-through;
  }
  .dot:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .tag {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .question,
  .text,
  .verdict p {
    margin: 0;
    font-family: var(--font-body);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  .question {
    color: var(--text);
  }
  .pair {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-4);
  }
  .text {
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 10%, transparent);
    color: var(--text);
  }
  .text.is-answer {
    border-left-color: var(--line-strong);
    background: none;
  }
  .verdict {
    min-height: 4.8em;
    color: var(--text);
  }
  .verdict .wait,
  .verdict .note {
    color: var(--text-2);
  }
  .verdict .note {
    margin-top: var(--sp-2);
  }
  @media (max-width: 40rem) {
    .pair {
      grid-template-columns: minmax(0, 1fr);
    }
    .verdict {
      min-height: 7em;
    }
  }
</style>
