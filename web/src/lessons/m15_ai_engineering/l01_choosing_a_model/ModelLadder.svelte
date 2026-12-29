<!--
  Ten real models did the same job, and each is a rung: the fastest on top. The learner sets what the
  job needs (right answers, memory, license) and rungs that fail are crossed out with the reason. The
  first one left standing is the choice. Open a rung to read what it got wrong.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Slider, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import {
    bySpeed,
    choose,
    mistakes,
    reasonOut,
    type Model,
    type Models,
    type SetId,
  } from './choose';

  const LESSON = 'm15_ai_engineering/l01_choosing_a_model';
  const START = { set: 'plain' as SetId, bar: 0, memory: 8, large: false };

  let data = $state<Models | null>(null);
  let set = $state<SetId>(START.set);
  let bar = $state(START.bar);
  let memory = $state(START.memory);
  let large = $state(START.large);
  let opened = $state<string | null>(null);

  onMount(async () => {
    data = await loadData<Models>(LESSON, 'models');
  });

  const needs = $derived({ set, bar, maxMemoryMb: memory * 1000, large });
  const rungs = $derived(data ? bySpeed(data.models, set) : []);
  const pick = $derived(data ? choose(data.models, needs) : null);
  const shown = $derived(rungs.find((m) => m.id === opened) ?? pick);
  const wrong = $derived(data && shown ? mistakes(data, shown, set) : []);

  const seconds = (ms: number) => `${(ms / 1000).toFixed(2)} s`;
  const gb = (mb: number) => `${(mb / 1000).toFixed(1)} GB`;
  function why(model: Model): string {
    const reason = reasonOut(model, needs);
    if (reason === 'license') return 'license';
    if (reason === 'memory') return 'too big';
    if (reason === 'bar') return 'below the bar';
    return model === pick ? 'your pick' : 'passes';
  }

  function reset() {
    ({ set, bar, memory, large } = START);
    opened = null;
  }
</script>

<Piece
  id="model-ladder"
  title="Ten models, one job"
  data="real"
  prompt="Raise the bar to 36 right answers. Then switch to the mixed messages and see who is left."
  source="lessons/m15_ai_engineering/l01_choosing_a_model/record.py"
  grid={false}
  onreset={reset}
>
  <div class="ladder">
    <div class="row head" aria-hidden="true">
      <span class="order">fastest first</span><span class="scale">right answers, of 40</span><span
        class="num"
      >
        time
      </span><span class="num mem">memory</span><span></span>
    </div>
    <ul>
      {#each rungs as model (model.id)}
        {@const out = reasonOut(model, needs) !== null}
        <li>
          <button
            type="button"
            class="row"
            class:is-out={out}
            class:is-pick={model === pick}
            class:is-shown={model === shown}
            aria-pressed={model === shown}
            onclick={() => (opened = model.id)}
          >
            <span class="name">{model.name}</span>
            <span class="track">
              <span class="fill" style:width="{(model.sets[set].right / 40) * 100}%"></span>
              {#if bar > 0}<span class="bar" style:left="{(bar / 40) * 100}%"></span>{/if}
              <span class="right">{model.sets[set].right}</span>
            </span>
            <span class="num">{seconds(model.sets[set].ms)}</span>
            <span class="num mem">{gb(model.memory_mb)}</span>
            <span class="why">{why(model)}</span>
          </button>
        </li>
      {/each}
    </ul>
    <section class="wrong" aria-live="polite">
      {#if shown && data}
        <h4>{shown.name} <span>{wrong.length} wrong of 40</span></h4>
        <ul>
          {#each wrong.slice(0, 3) as row (row.index)}
            <li>
              <span class="text">{row.text}</span>
              <span class="answer">
                sent to {row.answer < 0 ? 'no queue' : data.queues[row.answer]}, belongs to {data
                  .queues[row.queue]}
              </span>
            </li>
          {/each}
        </ul>
        {#if wrong.length > 3}<p>and {wrong.length - 3} more</p>{/if}
      {:else if data}
        <h4>Nobody is left. Lower the bar or give it more room.</h4>
      {/if}
    </section>
  </div>

  {#snippet readout()}
    <Readout label="your pick" value={pick?.name ?? 'nobody'} kind="param" large />
    {#if pick}
      <Readout label="plain messages" hint="of 40" value={String(pick.sets.plain.right)} />
      <Readout label="mixed messages" hint="of 40" value={String(pick.sets.mixed.right)} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Messages"
      bind:value={set}
      options={[
        { value: 'plain', label: 'Plain' },
        { value: 'mixed', label: 'Mixed' },
      ]}
    />
    <Slider
      label="Right answers needed"
      bind:value={bar}
      min={0}
      max={40}
      step={1}
      format={(v) => (v === 0 ? 'any' : `${v} of 40`)}
    />
    <Slider
      label="Memory available"
      bind:value={memory}
      min={1}
      max={8}
      step={0.5}
      format={(v) => `${v} GB`}
    />
    <Toggle label="We sell over $10M a year" bind:checked={large} />
  {/snippet}
</Piece>

<style>
  .ladder {
    display: grid;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    min-height: 34rem;
    align-content: start;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 2px;
  }
  li {
    margin: 0;
  }
  .row {
    display: grid;
    grid-template-columns: 8.5rem minmax(0, 1fr) 4rem 4.5rem 9rem;
    gap: var(--sp-3);
    align-items: center;
    width: 100%;
    padding: 0.35rem var(--sp-3);
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    background: none;
    color: var(--text);
    font: inherit;
    text-align: left;
  }
  .head {
    color: var(--text-3);
    padding-block: 0;
  }
  button.row {
    cursor: pointer;
  }
  .row.is-shown {
    border-color: var(--line-strong);
  }
  .row:focus-visible {
    outline: 3px solid var(--text);
    outline-offset: 1px;
  }
  .is-out {
    color: var(--text-3);
  }
  .is-out .name {
    text-decoration: line-through;
  }
  .is-pick .name,
  .is-pick .why {
    font-weight: 600;
    color: var(--c-param);
  }
  .why {
    padding-left: var(--sp-3);
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .track {
    position: relative;
    height: 1.25rem;
    border-radius: 3px;
    background: color-mix(in oklab, var(--text-3) 14%, transparent);
  }
  .fill {
    position: absolute;
    inset: 0 auto 0 0;
    border-radius: 3px;
    background: color-mix(in oklab, var(--c-param) 45%, transparent);
  }
  .is-out .fill {
    background: color-mix(in oklab, var(--text-3) 35%, transparent);
  }
  .is-pick .fill {
    background: var(--c-param);
  }
  .bar {
    position: absolute;
    inset: -5px auto -5px;
    width: 2px;
    margin-left: -1px;
    background: var(--text);
  }
  .right {
    position: absolute;
    left: 0.4rem;
    top: 50%;
    transform: translateY(-50%);
    padding: 0 0.3em;
    border-radius: 3px;
    background: var(--surface);
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .wrong {
    min-height: 9rem;
    margin-top: var(--sp-3);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .wrong ul {
    gap: var(--sp-2);
    margin-top: var(--sp-2);
  }
  .wrong li {
    display: grid;
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
    gap: 0 var(--sp-4);
  }
  .text {
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text);
  }
  .answer,
  .wrong p,
  h4 span {
    color: var(--text-2);
  }
  .wrong p {
    margin: var(--sp-2) 0 0;
  }
  h4 {
    margin: 0;
    font: inherit;
    font-weight: 600;
    color: var(--text);
  }
  h4 span {
    font-weight: 400;
    margin-left: var(--sp-2);
  }

  @media (max-width: 760px) {
    .row {
      grid-template-columns: minmax(0, 1fr) auto 3.2rem 3.4rem;
      gap: 0.25rem var(--sp-2);
      padding-inline: var(--sp-2);
    }
    .head .order,
    .head .scale {
      white-space: nowrap;
    }
    .head .scale {
      grid-column: 1 / -1;
      grid-row: 2;
    }
    .head .num:not(.mem) {
      grid-column: 3;
    }
    .track {
      grid-column: 1 / -1;
      grid-row: 2;
      height: 1.05rem;
    }
    .why {
      grid-column: 2;
      grid-row: 1;
      padding: 0;
    }
    .wrong {
      min-height: 12rem;
    }
    .wrong li {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
