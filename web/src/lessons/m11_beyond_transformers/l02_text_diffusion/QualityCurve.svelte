<!--
  QualityCurve: how many of 1,000 sentences come out correct against the number of rounds, with
  the left-to-right twin as the line to beat.

  Data: quality.json, written by lessons/m11_beyond_transformers/l02_text_diffusion/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';

  interface Quality {
    n: number;
    rounds: number[];
    diffusion: number[];
    left_to_right: number;
  }
  let q = $state<Quality | null>(null);
  onMount(async () => {
    q = await loadData<Quality>('m11_beyond_transformers/l02_text_diffusion', 'quality');
  });
</script>

<Piece
  id="rounds-against-quality"
  title="Fewer rounds, more broken sentences"
  data="real"
  prompt="Follow the green line back to 22 rounds. How many sentences still come out right?"
  source="lessons/m11_beyond_transformers/l02_text_diffusion/export.py"
  width="text"
>
  <LineChart
    label="Share of correct sentences against the number of rounds, for the diffusion model and for the left-to-right model"
    series={q
      ? [
          {
            name: 'diffusion',
            kind: 'prob',
            points: q.rounds.map((r, i) => [r, q!.diffusion[i]] as const),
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
</Piece>
