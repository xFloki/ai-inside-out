<!--
  LearnedPositions: how similar each pair of positions is, for a fixed sinusoidal table and for
  the table GPT-2 learned. Nobody told GPT-2 that position 20 is next to position 21.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import HeatCanvas from './HeatCanvas.svelte';
  import { LESSON, type SimilarityFile } from './position';

  let file = $state<SimilarityFile | null>(null);
  let failed = $state('');
  let hover = $state<{ row: number; col: number }>({ row: 20, col: 21 });

  onMount(() => {
    loadData<SimilarityFile>(LESSON, 'similarity')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const clip = (m: number[][]) => m.map((row) => row.map((v) => Math.max(0, v)));
  const maps = $derived(
    file
      ? [
          {
            name: 'sinusoidal (designed by hand)',
            values: clip(file.sinusoidal),
            raw: file.sinusoidal,
          },
          {
            name: 'GPT-2 small (learned from text)',
            values: clip(file.learned),
            raw: file.learned,
          },
        ]
      : [],
  );
</script>

<Piece
  id="learned-positions"
  title="How alike are two positions?"
  data="real"
  prompt="Tap or point at the bright diagonal of the right map, then away from it. Or set two positions with the sliders: try 20 and 21, then 20 and 60, then 0 and anything."
  source="lessons/m04_transformer/l03_position/gpt2_positions.py"
  onreset={() => (hover = { row: 20, col: 21 })}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <div class="maps">
      {#each maps as map (map.name)}
        <figure>
          <figcaption>{map.name}</figcaption>
          <div class="map">
            <HeatCanvas
              values={map.values}
              mode="vector"
              label={`Cosine similarity between the first ${file.n_positions} positions, ${map.name}`}
              onhover={(cell) => cell && (hover = cell)}
            />
            <span
              class="cross"
              style:left={`${((hover.col + 0.5) / file.n_positions) * 100}%`}
              style:top={`${((hover.row + 0.5) / file.n_positions) * 100}%`}
              aria-hidden="true"
            ></span>
          </div>
        </figure>
      {/each}
    </div>
    <p class="axes">
      Rows and columns are positions 0 to {file.n_positions - 1}. Brighter means the two position
      vectors point in more similar directions (cosine similarity, {file.d_model} dimensions).
    </p>
  {/if}

  {#snippet readout()}
    {#if file}
      <Readout
        label="positions"
        value={`${hover.row} and ${hover.col}`}
        hint={`${Math.abs(hover.row - hover.col)} apart`}
      />
      <Readout
        label="sinusoidal"
        value={fmt(file.sinusoidal[hover.row][hover.col], 3)}
        kind="vector"
      />
      <Readout
        label="GPT-2 learned"
        value={fmt(file.learned[hover.row][hover.col], 3)}
        kind="vector"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="First position (row)"
      value={hover.row}
      min={0}
      max={(file?.n_positions ?? 64) - 1}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      oninput={(v) => (hover = { row: v, col: hover.col })}
    />
    <Slider
      label="Second position (column)"
      value={hover.col}
      min={0}
      max={(file?.n_positions ?? 64) - 1}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      oninput={(v) => (hover = { row: hover.row, col: v })}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .maps {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 22rem));
    justify-content: center;
    gap: var(--sp-5);
  }
  figure {
    margin: 0;
  }
  figcaption {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .map {
    position: relative;
    aspect-ratio: 1;
    cursor: crosshair;
  }
  .cross {
    position: absolute;
    width: 9px;
    height: 9px;
    margin: -5px 0 0 -5px;
    border: 1.5px solid var(--text);
    border-radius: 50%;
    pointer-events: none;
  }
  .axes {
    margin: var(--sp-3) 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
    max-width: 46rem;
    margin-inline: auto;
  }
  @media (max-width: 30rem) {
    .maps {
      gap: var(--sp-3);
    }
  }
</style>
