<!--
  KeyTracker: two tiny state-space models follow the same dungeon game and must remember which key
  the player holds. For every event it shows how much of its memory each model keeps, and what
  each believes.

  Data: tracker.json, written by lessons/m11_beyond_transformers/l01_state_space_and_hybrids/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ModelName, type Tracker } from './types';

  const N = 64;
  const MODELS: { name: ModelName; title: string }[] = [
    { name: 'plain', title: 'Plain: one fixed setting' },
    { name: 'selective', title: 'Selective: set by each event' },
  ];

  let data = $state<Tracker | null>(null);
  const tl = new Timeline({ duration: 19.2, steps: N });
  onMount(async () => {
    data = await loadData<Tracker>(LESSON, 'tracker');
  });

  const now = $derived(tl.step);
  const isKey = (event: number) => event < (data?.n_keys ?? 0);
  const nameOf = (event: number) => data?.events[event] ?? '';
  const initial = (event: number) => (isKey(event) ? nameOf(event)[0].toUpperCase() : '·');
  const since = $derived.by(() => {
    if (!data) return 0;
    let i = now;
    while (i > 0 && !isKey(data.stream[i])) i--;
    return now - i;
  });
  const best = (row: number[]) => row.indexOf(Math.max(...row));
</script>

<Piece
  id="key-tracker"
  title="Which key do I hold?"
  data="real"
  prompt="Press play, or drag the scrubber to the end. Which model still knows the key?"
  source="lessons/m11_beyond_transformers/l01_state_space_and_hybrids/experiment.py"
  onreset={() => tl.reset()}
  grid={false}
>
  <Scene timeline={tl} ready={data !== null} speeds>
    {#snippet children()}
      {#if data}
        <div class="stream" role="img" aria-label="The stream of 64 events, with the keys marked">
          {#each data.stream as event, i (i)}
            <span class:is-key={isKey(event)} class:is-now={i === now} class:is-ahead={i > now}>
              {initial(event)}
            </span>
          {/each}
        </div>
        <p class="event">
          Event {now + 1}: <b>{nameOf(data.stream[now])}</b>
          <span>
            {since === 0 ? 'a new key' : `${since} since the ${nameOf(data.answer[now])}`}
          </span>
        </p>
        <div class="models">
          {#each MODELS as { name, title } (name)}
            {@const model = data.models[name]}
            {@const belief = model.beliefs[now]}
            {@const right = best(belief) === data.answer[now]}
            <section>
              <h4>{title}</h4>
              <div class="meter">
                <span>keeps</span>
                <div class="track">
                  <div class="bar is-keep" style:width={`${model.keep[now] * 100}%`}></div>
                </div>
                <b>{fmtPct(model.keep[now], 0)}</b>
              </div>
              <div class="beliefs">
                {#each belief as p, k (k)}
                  <div class="meter" class:is-answer={k === data.answer[now]}>
                    <span>{data.events[k]}</span>
                    <div class="track"><div class="bar" style:width={`${p * 100}%`}></div></div>
                    <b>{fmtPct(p, 0)}</b>
                  </div>
                {/each}
              </div>
              <p class="verdict">
                {right ? '✓ right' : '✗ wrong'}: says {data.events[best(belief)]}
              </p>
            </section>
          {/each}
        </div>
      {/if}
    {/snippet}
    {#snippet position()}
      event {now + 1}/{N}
    {/snippet}
  </Scene>
</Piece>

<style>
  .stream {
    display: grid;
    grid-template-columns: repeat(32, minmax(0, 1fr));
    gap: 2px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .stream span {
    display: grid;
    place-items: center;
    height: 1.5rem;
    border-radius: 3px;
    background: var(--surface-raised);
    color: var(--text-2);
  }
  .stream .is-key {
    background: color-mix(in oklab, var(--c-token) 40%, var(--surface));
    color: var(--text);
    font-weight: 700;
  }
  .stream .is-ahead {
    opacity: 0.45;
  }
  .stream .is-now {
    outline: 2px solid var(--text);
  }
  .event {
    display: flex;
    flex-wrap: wrap;
    gap: 0 0.5em;
    margin: var(--sp-3) 0 var(--sp-4);
    font-size: var(--fs-1);
  }
  .event span {
    margin-left: auto;
    color: var(--text-2);
  }
  .models {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));
    gap: var(--sp-5) var(--sp-6);
  }
  section {
    display: grid;
    gap: var(--sp-2);
  }
  h4 {
    margin: 0;
    font-size: var(--fs-1);
    font-weight: 600;
  }
  .beliefs {
    display: grid;
    gap: var(--sp-1);
    padding-top: var(--sp-2);
    border-top: 1px solid var(--line);
  }
  .meter {
    display: grid;
    grid-template-columns: 5.6rem 1fr 2.6rem;
    align-items: center;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .meter b {
    text-align: right;
    font-weight: 500;
  }
  .meter.is-answer {
    color: var(--text);
  }
  .meter.is-answer span::before {
    content: '▸';
  }
  .track {
    height: 10px;
    border-radius: 2px;
    background: var(--surface-sunk);
  }
  .bar {
    height: 100%;
    border-radius: 0 2px 2px 0;
    background: var(--c-prob);
  }
  .bar.is-keep {
    background: var(--c-vector);
  }
  .verdict {
    margin: 0;
    font-size: var(--fs-0);
  }
</style>
