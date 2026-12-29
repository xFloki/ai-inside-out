<!--
  What the trained model learned, measured on text it never saw: where each of the 16
  attention heads looks on average, and how good the guess would be if the model stopped
  after each sublayer. The numbers come from anatomy.py through export.py.

    <Anatomy client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Heatmap, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type Anatomy } from './types';

  let anatomy = $state<Anatomy | null>(null);
  let failure = $state<string | null>(null);
  let measure = $state<'accuracy' | 'loss'>('accuracy');
  let picked = $state<{ row: number; col: number } | null>(null);

  const offsetLabel = (k: number) => (k === 0 ? 'itself' : `${k} back`);
  const colLabels = $derived(anatomy ? [...anatomy.offsets.map(offsetLabel), 'line breaks'] : []);
  const rowLabels = $derived(
    anatomy ? anatomy.heads.map((h) => `block ${h.layer} head ${h.head}`) : [],
  );
  const values = $derived(anatomy ? anatomy.heads.map((h) => [...h.by_offset, h.to_newline]) : []);
  const stops = $derived(
    anatomy
      ? anatomy.stops.map((stop) => ({
          label: stop.label,
          value: measure === 'accuracy' ? stop.accuracy : stop.loss,
        }))
      : [],
  );
  const head = $derived(anatomy && picked ? anatomy.heads[picked.row] : null);
  const first = $derived(anatomy?.stops[0]);
  const last = $derived(anatomy?.stops[anatomy.stops.length - 1]);

  function reset() {
    measure = 'accuracy';
    picked = null;
  }

  onMount(() => {
    loadData<Anatomy>(LESSON, 'anatomy')
      .then((data) => (anatomy = data))
      .catch((error) => (failure = String(error)));
  });
</script>

<Piece
  id="what-it-learned"
  title="What each part learned"
  data="real"
  grid={false}
  prompt="Find the head that only looks one character back, and the head that looks for line breaks. Then see which sublayers improve the guess most."
  source="lessons/m04_transformer/l05_build_a_gpt/anatomy.py"
  onreset={reset}
>
  {#if failure}
    <p class="status">Could not load the measurements: {failure}</p>
  {:else if !anatomy}
    <p class="status">Loading the measurements…</p>
  {:else}
    <div class="anatomy">
      <section>
        <h4>Where each attention head looks</h4>
        <Heatmap
          {values}
          {rowLabels}
          {colLabels}
          kind="attention"
          domain={[0, 1]}
          showValues
          format={(v) => fmtPct(v, 0)}
          cellSize={64}
          aspect={2.4}
          bind:selected={picked}
          rowTitle="head"
          colTitle="share of attention on"
          label="Average share of attention of each of the 16 heads on the current character, the four before it, and on line breaks"
        />
        <p class="note">
          {#if head && picked}
            Block {head.layer}, head {head.head} puts {fmtPct(values[picked.row][picked.col], 0)}
            of its attention on {picked.col < anatomy.offsets.length
              ? picked.col === 0
                ? 'the current character'
                : `the character ${picked.col} back`
              : 'line breaks'}.
          {:else}
            Line breaks are {fmtPct(anatomy.newline_rate, 1)} of the characters. The first five columns
            of a row add up to less than 100% when the head also looks further back.
          {/if}
        </p>
      </section>
      <section>
        <h4>If the model stopped here</h4>
        <Segmented
          label="Score the early guess by"
          options={[
            { value: 'accuracy', label: 'Right guesses' },
            { value: 'loss', label: 'Loss' },
          ]}
          bind:value={measure}
        />
        <BarList
          items={stops}
          kind={measure === 'loss' ? 'grad' : 'prob'}
          max={measure === 'accuracy' ? 1 : undefined}
          format={(v) => (measure === 'accuracy' ? fmtPct(v, 0) : fmt(v, 2))}
          labelWidth="9.5rem"
          label={measure === 'accuracy'
            ? 'Share of next characters guessed right when reading the residual stream after each sublayer'
            : 'Loss of the guess when reading the residual stream after each sublayer'}
        />
        <p class="note">
          {measure === 'accuracy'
            ? 'How often the most likely character is the real next one.'
            : 'Average loss of the early guess. Lower is better.'}
        </p>
      </section>
    </div>
  {/if}

  {#snippet readout()}
    {#if anatomy && first && last}
      <Readout label="embedding alone" value={fmtPct(first.accuracy, 0)} hint="right" />
      <Readout label="after 4 blocks" value={fmtPct(last.accuracy, 0)} kind="prob" hint="right" />
      <Readout
        label="measured on"
        value={(anatomy.windows * anatomy.window_length).toLocaleString('en-US')}
        hint="unseen characters"
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .anatomy {
    display: grid;
    grid-template-columns: minmax(0, 6fr) minmax(0, 5fr);
    gap: var(--sp-6);
    align-items: start;
  }
  section {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .note {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
    min-height: 2.6em;
  }
  @media (max-width: 52rem) {
    .anatomy {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
