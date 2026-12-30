<!--
  Heads off: the copying score of the 144 heads of GPT-2, and how well the model repeats random
  tokens when some heads write nothing.

  Data: gpt2.json from lessons/m05_llms/l10_learning_from_the_prompt/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Heatmap, LineChart, Segmented, Readout, Goal } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, mean, withHoles, type Gpt2File } from './prompt';

  type Which = 'copiers' | 'random';

  let data = $state.raw<Gpt2File | null>(null);
  let failed = $state('');
  let count = $state('0');
  let which = $state<Which>('copiers');

  onMount(() => {
    loadData<Gpt2File>(LESSON, 'gpt2')
      .then((file) => (data = file))
      .catch((error: Error) => (failed = error.message));
  });

  const at = $derived(data ? data.heads_off.indexOf(Number(count)) : 0);
  const off = $derived(
    data ? (which === 'copiers' ? data.best : data.random[0]).slice(0, Number(count)) : [],
  );
  /** For random heads: the average of the five draws at this count. */
  const randomRight = $derived(
    data
      ? data.heads_off.map((_, i) => mean(data!.off_random.map((row) => row[i].second_right)))
      : [],
  );
  const bestRight = $derived(data ? data.off_best.map((row) => row.second_right) : []);
  const right = $derived((which === 'copiers' ? bestRight : randomRight)[at] ?? 0);
  const layers = Array.from({ length: 12 }, (_, i) => String(i));
  const line = (ys: number[]) => ys.map((y, i) => [i, y] as [number, number]);
</script>

<Piece
  id="heads-off"
  title="Take the copying heads out of GPT-2"
  data="real"
  prompt="Switch off the 8 strongest copiers and read the share of tokens it still gets right. Then switch off 8 random heads instead."
  source="lessons/m05_llms/l10_learning_from_the_prompt/gpt2_heads.py"
  grid={false}
  onreset={() => {
    count = '0';
    which = 'copiers';
  }}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data}
    <p class="status">Loading GPT-2's heads…</p>
  {:else}
    <div class="panels">
      <section>
        <h4>Copying score of every head</h4>
        <Heatmap
          values={withHoles(data.scores, off)}
          rowLabels={layers}
          colLabels={layers}
          rowTitle="layer"
          colTitle="head"
          kind="attention"
          domain={[0, 1]}
          format={(v) => fmtPct(v, 0)}
          showValues={false}
          cellSize={24}
          minCellSize={18}
          align="start"
          label={`Attention of each of the 144 heads on the token that followed last time. ${off.length} heads are switched off and drawn as holes.`}
        />
        <p class="note">
          {#if off.length}Holes are heads that are switched off{which === 'random'
              ? ', in one of the 5 random draws'
              : ''}.{:else}Bright heads look at what followed last time.{/if}
        </p>
      </section>
      <section>
        <h4>Tokens of the second copy guessed right</h4>
        <LineChart
          series={[
            {
              name: 'random heads',
              kind: which === 'random' ? 'prob' : 'neutral',
              dashed: true,
              points: line(randomRight),
            },
            {
              name: 'strongest copiers',
              kind: which === 'copiers' ? 'prob' : 'neutral',
              points: line(bestRight),
            },
          ]}
          label={`Share of the second copy guessed right against the number of heads switched off. Now: ${fmtPct(right, 0)}.`}
          xLabel="heads switched off, of 144"
          xDomain={[0, data.heads_off.length - 1]}
          xTicks={data.heads_off.map((_, i) => i)}
          xFormat={(i) => String(data!.heads_off[Math.round(i)] ?? '')}
          yDomain={[0, 1]}
          yFormat={(v) => fmtPct(v, 0)}
          cursor={at}
          height={280}
          legend="legend"
          showPoints
        />
      </section>
    </div>
  {/if}

  {#snippet readout()}
    <Readout
      label="second copy right"
      hint={which === 'random' ? 'average of 5 draws' : undefined}
      value={data ? fmtPct(right, 0) : '–'}
      kind="prob"
      large
    />
    <Readout label="heads off" value={count} kind="attention" />
    <Readout
      label="loss on the second copy"
      hint={which === 'random' ? 'average of 5 draws' : undefined}
      value={data
        ? fmt(
            which === 'copiers'
              ? data.off_best[at].second_loss
              : mean(data.off_random.map((row) => row[at].second_loss)),
            2,
          )
        : '–'}
      kind="grad"
    />
    <Goal
      id="m05-l10-break-the-copy"
      label="Bring the second copy under 50% right with as few heads as you can."
      met={which === 'copiers' && count === '8'}
      success="Eight heads of 144 are enough. Random heads barely matter at this number."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Heads switched off"
      bind:value={count}
      options={(data?.heads_off ?? [0]).map((n) => ({ value: String(n), label: String(n) }))}
    />
    <Segmented
      label="Which heads"
      bind:value={which}
      options={[
        { value: 'copiers', label: 'Strongest copiers' },
        { value: 'random', label: 'Random' },
      ]}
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
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 20rem), 1fr));
    gap: var(--sp-5);
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
