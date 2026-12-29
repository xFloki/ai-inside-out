<!--
  The small model answers all 40 mixed messages, and the ones it is least sure about go on to the large
  model. One mark per message, from least to most sure, so a wrong answer the small model is sure
  about sits far to the right and is handed over last.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { cascade, cascadeRows, type Models } from './choose';

  const LESSON = 'm15_ai_engineering/l01_choosing_a_model';
  const START = 0;
  const FIRST = 'gemma-4-e2b-it';
  interface Pair {
    small: string[];
    large: string;
  }

  let data = $state<Models | null>(null);
  let pair = $state<Pair | null>(null);
  let first = $state(FIRST);
  let handed = $state(START);
  let selected = $state(0);

  onMount(async () => {
    const [models, curve] = await Promise.all([
      loadData<Models>(LESSON, 'models'),
      loadData<Pair>(LESSON, 'cascade'),
    ]);
    data = models;
    pair = curve;
  });

  const small = $derived(data?.models.find((m) => m.id === first) ?? null);
  const large = $derived(data?.models.find((m) => m.id === pair?.large) ?? null);
  const rows = $derived(data && small && large ? cascadeRows(data, small, large, 'mixed') : []);
  const now = $derived(
    small && large && rows.length ? cascade(small, large, 'mixed', rows, handed) : null,
  );
  const all = $derived(
    small && large && rows.length
      ? {
          small: cascade(small, large, 'mixed', rows, 0),
          largeRight: large.sets.mixed.right,
          largeMs: large.sets.mixed.times.reduce((a, b) => a + b, 0) / rows.length,
        }
      : null,
  );
  const missed = $derived(rows.filter((r, i) => i >= handed && !r.smallRight).length);
  const row = $derived(rows[selected] ?? null);
  const seconds = (ms: number) => `${(ms / 1000).toFixed(2)} s`;

  /** The surest mark is often within a hair of 100%, and "100.0%" would hide that. */
  const percent = (p: number) => (p > 0.9995 ? 'over 99.9%' : `${(p * 100).toFixed(1)}%`);
  /** Rounded down, so the limit shown is never above the real one. */
  const limit = (p: number) =>
    p > 0.9999 ? '99.99%' : `${(Math.floor(p * 1000) / 10).toFixed(1)}%`;
  const threshold = $derived(rows[handed]?.confidence ?? 1);

  function answerOf(which: 'small' | 'large'): string {
    const model = which === 'small' ? small : large;
    const queue = model && row ? model.sets.mixed.answers[row.index] : -1;
    return queue < 0 ? 'no queue' : data!.queues[queue];
  }

  function move(event: KeyboardEvent) {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    selected = Math.min(rows.length - 1, Math.max(0, selected + step));
    const marks = (event.currentTarget as HTMLElement).parentElement!.querySelectorAll('button');
    (marks[selected] as HTMLElement | undefined)?.focus();
  }
</script>

<Piece
  id="cheap-first"
  title="Small model first, large model when in doubt"
  data="real"
  prompt="Hand over the 8 least sure messages. Then try the same with Qwen3.5 0.8B in front."
  source="lessons/m15_ai_engineering/l01_choosing_a_model/export.py"
  grid={false}
  onreset={() => {
    handed = START;
    first = FIRST;
    selected = 0;
  }}
>
  <div class="cheap">
    <div class="ends" aria-hidden="true">
      <span>{small?.name ?? ''} is least sure</span><span>most sure</span>
    </div>
    <div class="marks" role="group" aria-label="40 messages, from least to most sure">
      {#each rows as r, i (r.index)}
        {@const passed = i < handed}
        {@const right = passed ? r.largeRight : r.smallRight}
        <button
          type="button"
          class="mark"
          class:is-handed={passed}
          class:is-wrong={!right}
          class:is-selected={i === selected}
          tabindex={i === selected ? 0 : -1}
          aria-pressed={i === selected}
          aria-label={`${data!.messages.mixed[r.index].text} ${passed ? 'Handed over' : 'Kept'}, ${right ? 'right' : 'wrong'}`}
          onclick={() => (selected = i)}
          onkeydown={move}
        ></button>
      {/each}
    </div>
    <ul class="key">
      <li><i class="mark"></i>small model, right</li>
      <li><i class="mark is-handed"></i>large model, right</li>
      <li><i class="mark is-wrong"></i>wrong</li>
    </ul>
    <div class="below">
      {#if row && data && small && large}
        <div class="one" aria-live="polite">
          <p class="text">{data.messages.mixed[row.index].text}</p>
          <p>belongs to <b>{data.queues[data.messages.mixed[row.index].queue]}</b></p>
          <p>
            {small.name} says <b>{answerOf('small')}</b>, {percent(row.confidence)} sure
          </p>
          <p>
            {large.name}
            {selected < handed ? 'says' : 'was not asked. It would say'}
            <b>{answerOf('large')}</b>
          </p>
        </div>
      {/if}
      <table>
        <thead><tr><th></th><th>right of 40</th><th>average time</th></tr></thead>
        <tbody>
          <tr>
            <th>only {small?.name ?? ''}</th><td>{all?.small.right ?? ''}</td><td>
              {all ? seconds(all.small.ms) : ''}
            </td>
          </tr>
          <tr class="is-now">
            <th>small first</th><td>{now?.right ?? ''}</td><td>{now ? seconds(now.ms) : ''}</td>
          </tr>
          <tr>
            <th>only {large?.name ?? ''}</th><td>{all?.largeRight ?? ''}</td><td>
              {all ? seconds(all.largeMs) : ''}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>

  {#snippet readout()}
    <Readout label="right" hint="of 40" value={String(now?.right ?? 0)} large />
    <Readout label="average time" value={now ? seconds(now.ms) : ''} />
    <Readout
      label="handed over below"
      value={handed === 0 ? 'nothing' : handed === 40 ? 'everything' : limit(threshold)}
    />
    <Readout label="kept and wrong" value={String(missed)} kind="grad" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Who answers first"
      bind:value={first}
      options={(pair?.small ?? [FIRST]).map((id) => ({
        value: id,
        label: data?.models.find((m) => m.id === id)?.name ?? id,
      }))}
    />
    <Slider
      label="Hand over the least sure"
      bind:value={handed}
      min={0}
      max={40}
      step={1}
      format={(v) => `${v} of 40`}
      width="18rem"
    />
  {/snippet}
</Piece>

<style>
  .cheap {
    display: grid;
    gap: var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .ends {
    display: flex;
    justify-content: space-between;
    margin-bottom: calc(-1 * var(--sp-2));
  }
  .marks {
    display: grid;
    grid-template-columns: repeat(20, minmax(0, 1fr));
    gap: 0.25rem;
  }
  .mark {
    display: block;
    width: 100%;
    aspect-ratio: 1;
    max-height: 2.4rem;
    padding: 0;
    border: 2px solid transparent;
    border-radius: 4px;
    background: color-mix(in oklab, var(--text-3) 45%, transparent);
    cursor: pointer;
  }
  .mark.is-handed {
    background: var(--c-param);
  }
  .mark.is-wrong {
    background: linear-gradient(
      to top right,
      var(--c-grad) 0 50%,
      color-mix(in oklab, var(--c-grad) 30%, var(--surface)) 50% 100%
    );
    background-origin: border-box;
  }
  .mark.is-wrong.is-handed {
    border-color: var(--c-param);
  }
  .mark.is-selected {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .mark:focus-visible {
    outline: 3px solid var(--text);
    outline-offset: 2px;
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: 0.2rem var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .key li {
    display: flex;
    align-items: center;
    gap: 0.45em;
    margin: 0;
  }
  .key .mark {
    width: 0.8rem;
    border-radius: 2px;
    cursor: default;
  }
  .below {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-5);
    align-items: start;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .one {
    min-height: 7rem;
  }
  .one p {
    margin: 0 0 0.15rem;
  }
  .one .text {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
    margin-bottom: var(--sp-2);
  }
  .one b {
    font-weight: 600;
    color: var(--text);
  }
  table {
    border-collapse: collapse;
    margin: 0;
    width: 100%;
    max-width: 32rem;
    font: inherit;
  }
  th,
  td {
    padding: 0.25rem var(--sp-2) 0.25rem 0;
    border: 0;
    font: inherit;
    text-align: right;
    font-variant-numeric: tabular-nums;
    color: inherit;
  }
  tbody th,
  thead th:first-child {
    text-align: left;
  }
  .is-now {
    color: var(--text);
    font-weight: 600;
  }
  @media (max-width: 760px) {
    .below {
      grid-template-columns: minmax(0, 1fr);
    }
    .marks {
      grid-template-columns: repeat(10, minmax(0, 1fr));
    }
  }
</style>
