<!--
  PCA as a shadow: turn a line until the shadows of the points on it are as spread out as
  possible. The points are 150 irises; the share is computed here from the exported points
  and tested against the direction Python finds.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Goal, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { shareAlong } from './plane';

  const LESSON = 'm01_learning_from_data/l05_classic_algorithms';
  interface Flowers {
    x: number[];
    y: number[];
    mean: [number, number];
    angle: number;
    variance: [number, number];
  }

  let flowers = $state<Flowers | null>(null);
  let angle = $state(0);

  onMount(async () => {
    flowers = await loadData<Flowers>(LESSON, 'flowers');
  });

  const share = $derived(flowers ? shareAlong(flowers.x, flowers.y, angle) : 0);
  const best = $derived(
    flowers ? flowers.variance[0] / (flowers.variance[0] + flowers.variance[1]) : 1,
  );
  const met = $derived(flowers !== null && share > best - 0.005);

  const box = new ElementSize(640, 420);
  const w = $derived(Math.max(260, box.width));
  const h = $derived(Math.min(420, Math.max(280, w * 0.7)));
  const REACH = 4.1; // centimeters from the middle of the cloud to the edge of the picture
  const scale = $derived(Math.min(w, h) / (2 * REACH));
  const dir = $derived([Math.cos((angle * Math.PI) / 180), Math.sin((angle * Math.PI) / 180)]);
  const px = (cm: number) => w / 2 + cm * scale;
  const py = (cm: number) => h / 2 - cm * scale;
  const cloud = $derived(
    flowers
      ? flowers.x.map((x, i) => {
          const dx = x - flowers!.mean[0];
          const dy = flowers!.y[i] - flowers!.mean[1];
          const along = dx * dir[0] + dy * dir[1];
          return { x: dx, y: dy, sx: along * dir[0], sy: along * dir[1] };
        })
      : [],
  );
</script>

<Piece
  id="flower-shadow"
  title="Two measurements, one number"
  data="real"
  prompt="Turn the line until the shadows spread out as much as possible."
  source="lessons/m01_learning_from_data/l05_classic_algorithms/pca.py"
  width="text"
  grid={false}
  onreset={() => (angle = 0)}
>
  <div class="stage" use:box.observe>
    <svg
      width={w}
      height={h}
      role="img"
      aria-label={`150 flowers and their shadows on a line at ${angle} degrees`}
    >
      <line
        class="axis"
        x1={px(-REACH * dir[0])}
        y1={py(-REACH * dir[1])}
        x2={px(REACH * dir[0])}
        y2={py(REACH * dir[1])}
      />
      {#each cloud as p, i (i)}
        <line class="drop" x1={px(p.x)} y1={py(p.y)} x2={px(p.sx)} y2={py(p.sy)} />
      {/each}
      {#each cloud as p, i (i)}
        <circle class="flower" cx={px(p.x)} cy={py(p.y)} r="4" />
      {/each}
      {#each cloud as p, i (i)}
        <circle class="shadow" cx={px(p.sx)} cy={py(p.sy)} r="3" />
      {/each}
      <path class="ruler" d={`M12 ${h - 14}v-6m0 3h${scale}m0 -3v6`} />
      <text class="tick" x={12 + scale / 2} y={h - 26} text-anchor="middle">1 cm</text>
      <text class="tick" x={w - 8} y={h - 8} text-anchor="end">sepal length, cm →</text>
      <text class="tick" x="8" y="16">↑ petal length, cm</text>
    </svg>
  </div>

  {#snippet readout()}
    <Readout label="spread the line keeps" value={fmtPct(share, 1)} kind="vector" large />
    <Goal
      id="best-direction"
      label="Find the angle that keeps the most spread."
      {met}
      progress={flowers ? (share - 0.16) / (best - 0.16) : 0}
      success="This is the first principal component. One number per flower now keeps 96% of the spread."
    />
    <ul class="key" aria-label="Legend">
      <li><span class="dot"></span>a flower</li>
      <li><span class="dot is-shadow"></span>its shadow on the line</li>
    </ul>
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Angle of the line"
      bind:value={angle}
      min={0}
      max={180}
      step={1}
      format={(v) => `${v}°`}
    />
  {/snippet}
</Piece>

<style>
  .stage {
    min-height: 280px;
  }
  svg {
    display: block;
  }
  .axis {
    stroke: var(--c-vector);
    stroke-width: 2;
  }
  .ruler {
    fill: none;
    stroke: var(--text-2);
    stroke-width: 1.5;
  }
  .drop {
    stroke: var(--text-3);
    opacity: 0.45;
  }
  .flower {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 1;
  }
  .shadow {
    fill: var(--c-vector);
    stroke: var(--surface);
    stroke-width: 0.75;
  }
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .key {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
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
  .dot {
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 50%;
    background: var(--c-token);
  }
  .dot.is-shadow {
    background: var(--c-vector);
  }
</style>
