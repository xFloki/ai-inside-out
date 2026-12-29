<!--
  k-means, one half-step at a time: every point joins its nearest center, then every center
  moves to the middle of its points. Replays the exported runs from eight random starts.
  Membership is drawn as a line from the point to its center, so no group needs a color.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Piece, Readout, Scene, Segmented, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm01_learning_from_data/l05_classic_algorithms';
  const STARTS = [
    { value: '0', label: 'A' },
    { value: '2', label: 'B' },
    { value: '4', label: 'C' },
    { value: '5', label: 'D' },
  ] as const;

  interface State {
    centers: [number, number][];
    group: number[];
    inertia: number;
  }
  interface Data {
    x: number[];
    y: number[];
    runs: State[][];
  }

  let data = $state<Data | null>(null);
  let start = $state<(typeof STARTS)[number]['value']>('2');

  onMount(async () => {
    data = await loadData<Data>(LESSON, 'kmeans');
  });

  const run = $derived(data?.runs[Number(start)] ?? []);
  // A round has two halves: "join" draws the lines, "move" slides the centers. The last round
  // only joins, and nothing changes: the run has settled. Each run gets a clock of its length.
  const tl = $derived.by(() => {
    const halves = Math.max(1, 2 * run.length - 1);
    return new Timeline({ duration: halves * 1.1, steps: halves });
  });
  const round = $derived(Math.min(Math.floor(tl.step / 2), Math.max(0, run.length - 1)));
  const settled = $derived(run.length > 0 && Math.floor(tl.step / 2) >= run.length - 1);
  const moving = $derived(tl.step % 2 === 1 && !settled);
  const ease = (t: number) => t * t * (3 - 2 * t);
  const centers = $derived.by(() => {
    if (!run.length) return [];
    const from = run[round].centers;
    if (!moving) return from;
    const to = run[round + 1].centers;
    const t = ease(tl.stepT);
    return from.map(([x, y], j) => [x + (to[j][0] - x) * t, y + (to[j][1] - y) * t]);
  });
  // The sum belongs to the drawn lines, so it changes only once they have arrived.
  const sum = $derived(
    tl.step % 2 === 0 && !settled && tl.stepT * 1.6 < 1
      ? run[round - 1]?.inertia
      : run[round]?.inertia,
  );
  const reach = $derived(tl.step % 2 === 0 && !settled ? ease(Math.min(1, tl.stepT * 1.6)) : 1);

  const box = new ElementSize(640, 420);
  const w = $derived(Math.max(260, box.width));
  const h = $derived(Math.min(430, Math.max(280, w * 0.7)));
  const X = [-1.05, 1.0];
  const Y = [-1.1, 1.0];
  // The same scale on both axes: k-means measures distance, so distances must look right.
  const scale = $derived(Math.min(w / (X[1] - X[0]), h / (Y[1] - Y[0])));
  const px = (v: number) => w / 2 + (v - (X[0] + X[1]) / 2) * scale;
  const py = (v: number) => h / 2 - (v - (Y[0] + Y[1]) / 2) * scale;

  function reset() {
    start = '2';
    tl.reset();
  }
</script>

<Piece
  id="kmeans-steps"
  title="k-means finds four groups, or thinks it does"
  data="real"
  prompt="Play start B to the end. Then play start A, on the same points."
  source="lessons/m01_learning_from_data/l05_classic_algorithms/kmeans.py"
  width="text"
  onreset={reset}
>
  {#key tl}
    <Scene timeline={tl} ready={data !== null}>
      {#snippet children()}
        <div class="stage" use:box.observe>
          {#if data && run.length}
            <svg
              width={w}
              height={h}
              role="img"
              aria-label={`160 points and four centers, round ${round + 1}`}
            >
              {#each data.x as x, i (i)}
                {@const c = centers[run[round].group[i]]}
                <line
                  class="spoke"
                  x1={px(x)}
                  y1={py(data.y[i])}
                  x2={px(x + (c[0] - x) * reach)}
                  y2={py(data.y[i] + (c[1] - data.y[i]) * reach)}
                />
              {/each}
              {#each data.x as x, i (i)}
                <circle class="point" cx={px(x)} cy={py(data.y[i])} r="4" />
              {/each}
              {#each centers as c, j (j)}
                <rect class="center" x={px(c[0]) - 8} y={py(c[1]) - 8} width="16" height="16" />
              {/each}
            </svg>
          {:else}
            <p class="loading">Loading…</p>
          {/if}
        </div>
      {/snippet}
      {#snippet caption()}
        {#if settled}
          <p>
            Settled: no point changes group anymore.
            {start === '2' || start === '4'
              ? 'Two centers share one cloud, and one center has to cover two.'
              : 'Each cloud has a center of its own.'}
          </p>
        {:else if moving}
          <p>Next, each center slides to the middle of the points that joined it.</p>
        {:else}
          <p>Next, each point joins its closest center.</p>
        {/if}
      {/snippet}
      {#snippet position()}round {round + 1} of {run.length}{/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label={sum !== undefined && reach < 1
        ? 'sum of squared distances, last round'
        : 'sum of squared distances'}
      value={sum === undefined ? 'not joined yet' : fmt(sum, 2)}
      kind="grad"
      large
    />
    <ul class="key" aria-label="Legend">
      <li><span class="dot"></span>a point</li>
      <li><span class="square"></span>a center</li>
      <li><span class="join"></span>joined to</li>
    </ul>
  {/snippet}

  {#snippet controls()}
    <Segmented label="Random start" bind:value={start} options={STARTS} />
  {/snippet}
</Piece>

<style>
  .stage {
    min-height: 280px;
  }
  svg {
    display: block;
  }
  .spoke {
    stroke: var(--text-3);
    stroke-width: 1;
    opacity: 0.65;
  }
  .point {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 1;
  }
  .center {
    fill: var(--c-param);
    stroke: var(--surface);
    stroke-width: 2.5;
  }
  .key {
    list-style: none;
    display: flex;
    gap: var(--sp-4);
    margin: 0;
    padding: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    margin: 0;
  }
  .dot,
  .square {
    width: 0.6rem;
    height: 0.6rem;
    background: var(--c-token);
    border-radius: 50%;
  }
  .join {
    width: 1.2rem;
    border-top: 1.5px solid var(--text-3);
  }
  .square {
    border-radius: 0;
    background: var(--c-param);
  }
  .loading {
    color: var(--text-3);
    text-align: center;
  }
</style>
