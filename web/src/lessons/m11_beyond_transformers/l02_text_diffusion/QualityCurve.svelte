<!--
  QualityCurve: how many of 1,000 sentences come out correct against the number of rounds, with
  the left-to-right twin as the line to beat.

  Data: quality.json, written by lessons/m11_beyond_transformers/l02_text_diffusion/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';

  interface Quality {
    n: number;
    rounds: number[];
    diffusion: number[];
    left_to_right: number;
  }
  const START = 44;
  let q = $state<Quality | null>(null);
  let rounds = $state(START);
  const chosen = $derived(q ? fmtPct(q.diffusion[q.rounds.indexOf(rounds)], 0) : '–');
  onMount(async () => {
    q = await loadData<Quality>('m11_beyond_transformers/l02_text_diffusion', 'quality');
  });
</script>

<Piece
  id="rounds-against-quality"
  title="Fewer rounds, more broken sentences"
  data="real"
  prompt="Go down from 44 rounds, one step at a time. When does it stop being useful?"
  source="lessons/m11_beyond_transformers/l02_text_diffusion/export.py"
  width="text"
  onreset={() => (rounds = START)}
  grid={false}
>
  <LineChart
    label="Share of correct sentences against the number of rounds, for the diffusion model and for the left-to-right model"
    series={q
      ? [
          {
            name: 'diffusion',
            kind: 'prob',
            // Drawn from the right down to the chosen setting: going there reveals the curve.
            points: q.rounds
              .map((r, i) => [r, q!.diffusion[i]] as const)
              .filter(([r]) => r >= rounds),
          },
          {
            name: 'left to right, 44 calls',
            kind: 'neutral',
            dashed: true,
            points: [
              [1, q.left_to_right],
              [44, q.left_to_right],
            ],
          },
        ]
      : []}
    xLabel="rounds (calls to the model)"
    yLabel="correct sentences"
    xDomain={[0, 45]}
    yDomain={[0, 1]}
    xFormat={(v) => fmt(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    height={250}
    showPoints
    legend="legend"
  />
  {#snippet readout()}
    <Readout label="diffusion, correct" value={chosen} kind="prob" />
    <Readout label="left to right" value={q ? fmtPct(q.left_to_right, 0) : '–'} kind="neutral" />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Rounds of diffusion"
      options={[4, 8, 11, 16, 22, 30, 44]}
      bind:value={rounds}
    />
  {/snippet}
</Piece>
