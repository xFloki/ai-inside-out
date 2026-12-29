<!--
  CacheLab: the model writes 48 characters. For each one, see which characters it has to read and
  how many multiplications that takes, with and without a KV cache.

  Data: web/public/data/m14_java_ai/l05_local_inference/writing.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Goal, Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { cellStates, LESSON, totals, visible, type WritingData } from './writing';

  let data = $state<WritingData | null>(null);
  let count = $state(1);
  let memory = $state<'cache' | 'none'>('cache');

  onMount(() => {
    loadData<WritingData>(LESSON, 'writing').then((d) => (data = d));
  });

  const step = $derived(data?.steps[count - 1] ?? null);
  const text = $derived(data ? [...data.prompt, ...data.steps.map((s) => s.text)] : []);
  const states = $derived(
    data ? cellStates(data.prompt.length, data.steps.length, count, memory === 'cache') : [],
  );
  const reading = $derived(states.filter((s) => s === 'read').length);
  const sum = $derived(totals(data?.steps ?? [], count));
  const now = $derived(step ? (memory === 'cache' ? step.withCache : step.withoutCache) : 0);
  const millions = (n: number) =>
    `${(n / 1e6).toLocaleString('en-US', { minimumFractionDigits: n < 1e8 ? 1 : 0, maximumFractionDigits: n < 1e8 ? 1 : 0 })} M`;
</script>

<Piece
  id="cache-lab"
  title="Writing one character at a time"
  data="real"
  prompt="Drag the slider and watch what is read. Then take the cache away."
  source="lessons/m14_java_ai/l05_local_inference/src/main/java/aiinsideout/m14_java_ai/l05_local_inference/Gpt.java"
  grid={false}
  onreset={() => {
    count = 1;
    memory = 'cache';
  }}
>
  {#if data && step}
    <div class="lab">
      <div>
        <h4>The text so far</h4>
        <p class="cells">
          {#each text as character, i (i)}
            <span class={states[i]}>{states[i] === 'later' ? '' : visible(character)}</span>
          {/each}
        </p>
        <ul class="key">
          <li><span class="read"></span>read now</li>
          <li><span class="kept"></span>kept from before</li>
          <li><span class="new"></span>written now</li>
        </ul>
        <div class="slider">
          <Slider
            label="Character"
            bind:value={count}
            min={1}
            max={48}
            step={1}
            format={(v) => String(v)}
          />
        </div>
      </div>
      <div class="side">
        <h4>Likeliest characters here</h4>
        <BarList
          label="Probabilities of the next character"
          max={1}
          items={step.top.map((c) => ({
            label: visible(c.text),
            value: c.probability,
            kind: c.text === step.text ? 'prob' : 'neutral',
          }))}
          format={(v) => (v < 0.001 ? '<0.1%' : `${(v * 100).toFixed(1)}%`)}
        />
        <p class="note">At temperature 0.8. Green is the one the program picked.</p>
      </div>
      <div class="totals">
        <h4>Multiplications for the whole text so far</h4>
        <div class="bar" class:is-off={memory !== 'cache'}>
          <span>with cache</span>
          <i style:width={`${Math.max(0.3, 100 / sum.ratio)}%`}></i>
          <b>{millions(sum.withCache)}</b>
        </div>
        <div class="bar" class:is-off={memory === 'cache'}>
          <span>without</span>
          <i style:width="100%"></i>
          <b>{millions(sum.withoutCache)}</b>
        </div>
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}
  {#snippet controls()}
    <Segmented
      label="Between characters, keep"
      bind:value={memory}
      options={[
        { value: 'cache', label: 'keys and values' },
        { value: 'none', label: 'nothing' },
      ]}
    />
  {/snippet}
  {#snippet readout()}
    <Readout label="characters read now" value={String(reading)} kind="token" />
    <Readout label="multiplications now" value={millions(now)} />
    <Readout label="without / with cache" value={`${sum.ratio.toFixed(1)}×`} />
    <Goal
      id="ten-times"
      label="Drag until the cache has saved nine tenths of the work."
      met={sum.ratio >= 10}
      success="From character 16 on, the program without a cache has done ten times the work."
    />
  {/snippet}
</Piece>

<style>
  .lab {
    display: grid;
    gap: var(--sp-4);
  }
  @media (min-width: 800px) {
    .lab {
      grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    }
    .totals {
      grid-column: 1 / -1;
    }
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .cells {
    display: grid;
    grid-template-columns: repeat(11, minmax(0, 1fr));
    gap: 3px;
    max-width: 28rem;
    margin: 0 0 var(--sp-3);
  }
  .cells span {
    display: grid;
    place-items: center;
    height: 1.9rem;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    line-height: 1;
  }
  .read {
    border-color: var(--c-token) !important;
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
    color: var(--text);
  }
  .kept {
    color: var(--text);
    border-color: var(--c-neutral) !important;
    background: color-mix(in oklab, var(--c-neutral) 22%, transparent);
  }
  .later {
    border-style: dashed !important;
  }
  .new {
    border-color: var(--c-prob) !important;
    background: color-mix(in oklab, var(--c-prob) 30%, transparent);
    color: var(--text);
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
  }
  .key span {
    width: 0.9rem;
    height: 0.9rem;
    border: 1px solid var(--line);
    border-radius: 2px;
  }
  .bar {
    display: grid;
    grid-template-columns: 6rem minmax(0, 1fr) 6rem;
    align-items: center;
    gap: var(--sp-2);
    margin-bottom: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  @media (max-width: 480px) {
    .bar {
      grid-template-columns: 1fr auto;
      margin-bottom: var(--sp-2);
    }
    .bar i {
      grid-column: 1 / -1;
      grid-row: 2;
    }
  }
  .slider {
    max-width: 28rem;
    margin-top: var(--sp-3);
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .bar i {
    height: 0.8rem;
    border-radius: 0 3px 3px 0;
    background: var(--c-neutral);
  }
  .bar b {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .bar.is-off span,
  .bar.is-off b {
    color: var(--text-2);
    font-weight: 400;
  }
  .bar.is-off i {
    opacity: 0.55;
  }
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
