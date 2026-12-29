<!--
  CacheRace: which token positions go through the network at every call, without and with a KV
  cache. Columns are calls, rows are the letters of the text.

  Data: race.json, written by lessons/m04_transformer/l07_kv_cache/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Scene, Timeline } from '@kit';
  import { loadData } from '@core/data';

  interface Race {
    prompt: string;
    written: string;
    calls: { length: number; without_total: number; with_total: number }[];
  }
  const N_CALLS = 8;
  let race = $state<Race | null>(null);
  const tl = new Timeline({ duration: 12, steps: N_CALLS });
  const box = new ElementSize(420, 300);
  onMount(async () => {
    race = await loadData<Race>('m04_transformer/l07_kv_cache', 'race');
  });

  const call = $derived(tl.step);
  const rows = $derived((race?.prompt.length ?? 4) + N_CALLS - 1);
  /** Share of the current column that has been computed. */
  const grown = $derived(
    tl.playing || tl.t % tl.stepDuration > 1e-6 ? Math.min(1, tl.stepT * 1.4) : 1,
  );

  const LEFT = 60;
  const TOP = 30;
  const cell = $derived(Math.min(64, (box.width - LEFT) / N_CALLS));
  const height = $derived(TOP + rows * 18 + 6);

  type CellState = 'computed' | 'reused' | 'none';
  function stateOf(cached: boolean, row: number, col: number): CellState {
    const length = (race?.prompt.length ?? 4) + col;
    if (col > call || row >= length) return 'none';
    const first = cached && col > 0 ? length - 1 : 0;
    if (row < first) return 'reused';
    if (col === call && (row - first + 1) / (length - first) > grown + 1e-9) return 'none';
    return 'computed';
  }
  const total = $derived((cached: boolean) => {
    const c = race?.calls[call];
    if (!c) return '–';
    const size = cached && call > 0 ? 1 : c.length;
    const lit = Math.floor(grown * size + 1e-9);
    return String((cached ? c.with_total : c.without_total) - size + lit);
  });
  /** Rows are letters: the prompt first, then what the model wrote. The last one written is never read. */
  const letters = $derived(
    race ? Array.from(race.prompt + race.written, (ch) => (ch === ' ' ? '␣' : ch)) : [],
  );
  const nPrompt = $derived(race?.prompt.length ?? 4);
  const PANELS = [
    { cached: false, title: 'Without a cache' },
    { cached: true, title: 'With a KV cache' },
  ];
</script>

<Piece
  id="cache-race"
  title="Read it all again, or remember"
  data="real"
  prompt="Press play. Compare how many letters each version has read when the eighth new one is out."
  source="lessons/m04_transformer/l07_kv_cache/kv_cache.py"
  onreset={() => tl.reset()}
  grid={false}
>
  <Scene timeline={tl} ready={race !== null} speeds>
    {#snippet children()}
      <div class="panels">
        {#each PANELS as { cached, title } (title)}
          <section>
            <header>
              <h4>{title}</h4>
              <Readout label="letters read" value={total(cached)} kind="token" />
            </header>
            <div class="screen" use:box.observe>
              <svg width="100%" {height} role="img" aria-label={`${title}: call ${call + 1} of 8`}>
                <text class="axis" x="0" y="20">call</text>
                {#each { length: N_CALLS } as _, col (col)}
                  <text
                    class="axis"
                    class:is-now={col === call}
                    x={LEFT + (col + 0.5) * cell}
                    y="20"
                    text-anchor="middle"
                  >
                    {col + 1}
                  </text>
                {/each}
                {#each { length: rows } as _, row (row)}
                  <text class="axis" x="0" y={TOP + row * 18 + 13}>
                    {row < nPrompt ? 'given' : 'new'}
                    <tspan class="letter" x="42">{letters[row] ?? ''}</tspan>
                  </text>
                  {#each { length: N_CALLS } as _, col (col)}
                    <rect
                      class={stateOf(cached, row, col)}
                      class:is-now={col === call}
                      x={LEFT + col * cell + 1}
                      y={TOP + row * 18 + 1}
                      width={cell - 3}
                      height="15"
                      rx="3"
                    />
                  {/each}
                {/each}
              </svg>
            </div>
          </section>
        {/each}
      </div>
      <Legend
        items={[
          { kind: 'token', label: 'read (bright: in this call)' },
          { kind: 'vector', label: 'kept in the cache' },
        ]}
      />
      <p class="note">The eighth new letter is not in the rows: it is written, but never read.</p>
    {/snippet}
    {#snippet position()}
      call {call + 1}/{N_CALLS}
    {/snippet}
  </Scene>
</Piece>

<style>
  .note {
    font-family: var(--font-body);
    margin: var(--sp-3) 0 0;
    color: var(--text-2);
    font-size: var(--fs-0);
  }
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-5) var(--sp-7);
    margin-bottom: var(--sp-4);
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-1) var(--sp-3);
    margin-bottom: var(--sp-3);
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
  }
  svg {
    display: block;
  }
  .axis {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .letter {
    fill: var(--text);
    font-weight: 600;
  }
  .axis.is-now {
    fill: var(--text);
    font-weight: 600;
  }
  .computed {
    fill: var(--c-token);
    opacity: 0.6;
  }
  .computed.is-now {
    opacity: 1;
  }
  .reused {
    fill: var(--c-vector);
    opacity: 0.8;
  }
  .none {
    fill: var(--surface-sunk);
  }
</style>
