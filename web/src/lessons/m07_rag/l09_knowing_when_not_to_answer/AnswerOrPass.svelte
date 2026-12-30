<!--
  120 questions that a real model answered. The learner sorts the answers by one of three scores,
  moves the line between "show it" and "pass it on", and reads the answers next to the line.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import {
    LESSON,
    SCORES,
    bill,
    coverage,
    errorRate,
    showTop,
    surestFirst,
    type Item,
    type ScoreName,
  } from './pass';

  const START = 91;
  let items = $state.raw<Item[]>([]);
  let name = $state<ScoreName>('similarity');
  let shown = $state(START);
  let price = $state<'3' | '10' | '30'>('10');
  /** The answer the learner opened. Null: the last one let through. */
  let opened = $state<string | null>(null);

  onMount(async () => {
    items = (await loadData<{ items: Item[] }>(LESSON, 'items')).items;
  });

  const ranked = $derived(surestFirst(items, name));
  const declined = $derived(items.filter((item) => item.verdict === 'declined'));
  const all = $derived([...ranked, ...declined]);
  const outcome = $derived(showTop(ranked, shown, items.length || 120));
  const at = $derived(
    Math.max(
      0,
      opened === null ? Math.max(0, shown - 1) : all.findIndex((item) => item.id === opened),
    ),
  );
  const item = $derived(all[at]);

  function status(i: number, it: Item): string {
    if (it.verdict === 'declined') return 'the model declined by itself';
    return `${it.verdict}, ${i < shown ? 'shown' : 'passed on'}`;
  }
  function onkeydown(event: KeyboardEvent) {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!step || !all.length) return;
    event.preventDefault();
    opened = all[Math.max(0, Math.min(all.length - 1, at + step))].id;
  }
  function reset() {
    name = 'similarity';
    shown = START;
    price = '10';
    opened = null;
  }
</script>

<Piece
  id="answer-or-pass"
  title="Answer, or pass it on"
  data="real"
  prompt="Slide left until at most 4 wrong answers get through, and count the right ones that are left. Then try another way to sort."
  source="lessons/m07_rag/l09_knowing_when_not_to_answer/answer_or_pass.py"
  onreset={reset}
>
  <div class="layout">
    <div>
      <p class="cap"><span>surest first</span><span>120 questions</span></p>
      <div
        class="tiles"
        role="listbox"
        tabindex="0"
        aria-label="The questions, surest answer first. Arrow keys move between them."
        aria-activedescendant={item ? `aop-${item.id}` : undefined}
        {onkeydown}
      >
        {#each all as it, i (it.id)}
          <!-- The listbox handles the keys; a click is a shortcut for them. -->
          <!-- svelte-ignore a11y_click_events_have_key_events -->
          <span
            id={`aop-${it.id}`}
            class={`tile ${it.verdict}`}
            class:is-passed={i >= shown}
            class:is-open={i === at}
            role="option"
            tabindex="-1"
            aria-selected={i === at}
            aria-label={`${it.question} ${status(i, it)}`}
            onclick={() => (opened = it.id)}
          >
            {it.verdict === 'wrong' ? '×' : ''}
          </span>
        {/each}
      </div>
      <div class="slide">
        <Slider
          label="Show the surest"
          bind:value={
            () => shown,
            (n) => {
              shown = n;
              opened = null;
            }
          }
          min={0}
          max={START}
          step={1}
          format={(v) => `${v} answers`}
          kind="param"
        />
      </div>
      <ul class="legend" aria-hidden="true">
        <li><i class="tile right"></i>right</li>
        <li><i class="tile wrong">×</i>wrong</li>
        <li><i class="tile right is-passed"></i><i class="tile wrong is-passed">×</i>passed on</li>
        <li><i class="tile declined"></i>declined by itself</li>
      </ul>
    </div>
    <div class="card" aria-live="polite">
      {#if item}
        <p class="cap">
          <span>
            {opened !== null
              ? 'the one you opened'
              : shown
                ? 'last one let through'
                : 'none let through; the surest is'}
          </span>
        </p>
        <p class="question">{item.question}</p>
        <dl>
          <dt>model</dt>
          <dd>{item.said}</dd>
          <dt>handbook</dt>
          <dd>{item.answer ?? 'It does not say.'}</dd>
          <dt>excerpts</dt>
          <dd>{item.found ? 'hold the answer' : 'do not hold the answer'}</dd>
        </dl>
        <p class={`status ${item.verdict}`}>{status(at, item)}</p>
      {:else}
        <p class="cap">Loading…</p>
      {/if}
    </div>
  </div>

  {#snippet readout()}
    <Readout label="answered" value={fmtPct(coverage(outcome), 0)} hint="coverage" />
    <Readout label="right" value={fmt(outcome.right, 0)} kind="prob" />
    <Readout label="wrong" value={fmt(outcome.wrong, 0)} kind="grad" />
    <Readout
      label="of the answers, wrong"
      value={shown ? fmtPct(errorRate(outcome), 0) : 'no answers'}
      hint="error rate"
    />
    <Readout
      label="bill per 100"
      value={fmt(bill(outcome, Number(price)), 0)}
      hint="passing all on: 100"
      kind="grad"
    />
    <Goal
      id="m07-l09-sixty-right"
      met={outcome.right >= 60 && outcome.wrong <= 4}
      label="Show at least 60 right answers and at most 4 wrong ones"
      success="Same answers, better order: only one of the three scores can do it."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Sort by" bind:value={name} options={SCORES} />
    <Segmented label="A wrong answer costs" bind:value={price} options={['3', '10', '30']} />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 20rem;
    gap: var(--sp-6);
  }
  .cap {
    display: flex;
    justify-content: space-between;
    margin: 0 0 var(--sp-2);
    font: var(--fs-00) var(--font-mono);
    color: var(--text-2);
  }
  .tiles {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(1.6rem, 1fr));
    gap: 4px;
  }
  .tile {
    position: relative;
    display: grid;
    place-items: center;
    aspect-ratio: 1;
    border: 1.5px solid var(--kind);
    background: var(--kind);
    color: var(--inst-panel);
    font: 700 var(--fs-0) / 1 var(--font-mono);
    cursor: pointer;
  }
  .right {
    --kind: var(--c-prob);
  }
  .wrong {
    --kind: var(--c-grad);
  }
  .declined {
    --kind: var(--c-neutral);
  }
  .tile.is-passed {
    background: transparent;
    color: var(--kind);
    opacity: 0.55;
  }
  .tile.declined {
    border-style: dashed;
    background: transparent;
    opacity: 0.7;
  }
  .tile.is-open {
    outline: 2px solid var(--text);
    outline-offset: 1px;
    opacity: 1;
  }
  .slide {
    margin-top: var(--sp-4);
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-4);
    margin: var(--sp-3) 0 0;
    padding: 0;
    list-style: none;
    font: var(--fs-00) var(--font-mono);
    color: var(--text-2);
  }
  .legend li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .legend .tile {
    width: 1rem;
    font-size: var(--fs-00);
    cursor: default;
  }
  .card {
    min-height: 17rem;
  }
  .question {
    margin: 0 0 var(--sp-3);
    font-size: var(--fs-2);
    line-height: 1.3;
    color: var(--text);
  }
  dl {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: var(--sp-2) var(--sp-3);
    margin: 0;
    font-size: var(--fs-0);
    color: var(--text);
  }
  dt {
    font: var(--fs-00) / 1.8 var(--font-mono);
    color: var(--text-3);
  }
  dd {
    margin: 0;
  }
  .status {
    margin: var(--sp-3) 0 0;
    padding-left: var(--sp-3);
    border-left: 3px solid var(--kind);
    font: var(--fs-0) var(--font-mono);
    color: var(--text);
  }
  @media (max-width: 46rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
    .card {
      min-height: 14rem;
    }
  }
</style>
