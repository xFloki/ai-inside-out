<!--
  CacheRace: which token positions go through the network at every call, without and with a KV
  cache. Columns are calls, rows are positions in the text.

  Data: race.json, written by lessons/m04_transformer/l07_modern_variants/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Scene, Timeline } from '@kit';
  import { loadData } from '@core/data';

  interface Race {
    n_prompt: number;
    n_new: number;
    calls: { length: number; without_total: number; with_total: number }[];
  }
  const N_CALLS = 8;
  let race = $state<Race | null>(null);
  const tl = new Timeline({ duration: 12, steps: N_CALLS });
  const box = new ElementSize(420, 300);
  onMount(async () => {
    race = await loadData<Race>('m04_transformer/l07_modern_variants', 'race');
  });

  const call = $derived(tl.step);
  const rows = $derived((race?.n_prompt ?? 4) + N_CALLS - 1);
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
    const length = (race?.n_prompt ?? 4) + col;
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
  const PANELS = [
    { cached: false, title: 'Without a cache' },
    { cached: true, title: 'With a KV cache' },
  ];
</script>

<Piece
  id="cache-race"
  title="Read it all again, or remember"
  data="real"
  prompt="Press play. Compare how many positions each version has computed when the eighth token is out."
  source="lessons/m04_transformer/l07_modern_variants/kv_cache.py"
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
              <Readout label="computed so far" value={total(cached)} kind="vector" />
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
                    {row < 4 ? 'prompt' : `new ${row - 3}`}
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
          { kind: 'vector', label: 'computed (bright: in this call)' },
          { kind: 'neutral', label: 'read from the cache' },
        ]}
      />
    {/snippet}
    {#snippet position()}
      call {call + 1}/{N_CALLS}
    {/snippet}
  </Scene>
</Piece>

<style>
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
  .axis.is-now {
    fill: var(--text);
    font-weight: 600;
  }
  .computed {
    fill: var(--c-vector);
    opacity: 0.6;
  }
  .computed.is-now {
    opacity: 1;
  }
  .reused {
    fill: var(--c-neutral);
    opacity: 0.55;
  }
  .none {
    fill: var(--surface-sunk);
  }
</style>
