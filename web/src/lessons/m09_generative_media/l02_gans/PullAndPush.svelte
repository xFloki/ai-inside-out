<!--
  The smallest two-player game: one player moves x to make x·y small, the other moves y to
  make it large. The learner sees why two downhill walks at once need not arrive anywhere,
  and finds the setting that does.

  Computed in the browser by a port of `xy_game` (gans.ts), tested against the export.
-->
<script lang="ts">
  import {
    Piece,
    Scene,
    Segmented,
    Slider,
    Readout,
    LineChart,
    Goal,
    Timeline,
    ElementSize,
  } from '@kit';
  import { fmt, fmtSigned } from '@core/format';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import { xyGame } from './gans';

  const STEPS = 40;
  const DOMAIN = [-3.4, 3.4, -3.4, 3.4] as const;
  const TURNS = [
    { value: 'once', label: 'at once' },
    { value: 'turns', label: 'in turns' },
  ] as const;

  let lr = $state(0.2);
  let turns = $state<'once' | 'turns'>('once');
  let penalty = $state(0);
  let start = $state<[number, number]>([1, 1]);

  const tl = new Timeline({ duration: 8, steps: STEPS });
  const stage = new ElementSize(900, 420);
  const wide = $derived(stage.width >= 700);

  const path = $derived(
    xyGame(start[0], start[1], { lr, steps: STEPS, alternating: turns === 'turns', penalty }),
  );
  const shown = $derived(Math.min(STEPS, Math.floor((tl.t / tl.duration) * STEPS + 1e-6)));
  const distance = $derived(path.map(([x, y]) => Math.hypot(x, y)));
  const end = $derived(distance[STEPS]);
  /** What one step does to the squared size of the path in the long run: above 1 it escapes. */
  const growth = $derived(1 - lr * penalty + (turns === 'once' ? lr * lr : 0));

  function draw(p: Painter) {
    p.grid([-2, -1, 0, 1, 2]);
    const { ctx } = p;
    ctx.strokeStyle = p.color('param');
    ctx.lineWidth = 1.75;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    path.slice(0, shown + 1).forEach(([x, y], i) => {
      if (i === 0) ctx.moveTo(p.x(x), p.y(y));
      else ctx.lineTo(p.x(x), p.y(y));
    });
    ctx.stroke();
    p.dots(path.slice(0, shown + 1).flat(), shown + 1, p.color('param'), 2.6);
    ctx.strokeStyle = p.token('--text');
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(p.x(0), p.y(0), 7, 0, 2 * Math.PI);
    ctx.stroke();
    const [x, y] = path[shown];
    ctx.fillStyle = p.color('param');
    ctx.strokeStyle = p.token('--surface');
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(p.x(x), p.y(y), 7, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();
    p.axes('x', 'y');
  }

  function toEnd() {
    tl.pause();
    tl.seek(tl.duration);
  }
  function replay() {
    tl.reset();
    tl.play();
  }
  function reset() {
    lr = 0.2;
    turns = 'once';
    penalty = 0;
    start = [1, 1];
    tl.reset();
  }
</script>

<Piece
  id="pull-and-push"
  title="Two players, one number"
  data="real"
  prompt="Press play. Then change one control at a time and see which one brings the players to rest."
  source="lessons/m09_generative_media/l02_gans/gans.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} autoplay speeds>
    {#snippet children()}
      <div class="panels" class:is-wide={wide} use:stage.observe>
        <Plot
          domain={DOMAIN}
          {draw}
          maxSize={400}
          point={start}
          onpoint={(x, y) => {
            start = [x, y];
            toEnd();
          }}
          label={`The path of the two players over ${STEPS} steps. It ends ${fmt(end)} away from the balance point. Drag or use the arrow keys to choose the start.`}
        />
        <LineChart
          label="Distance from the balance point after every step"
          series={[
            {
              name: 'distance',
              kind: 'param',
              points: distance.map((d, i) => [i, d] as [number, number]),
            },
          ]}
          xLabel="step"
          yLabel="distance from balance"
          yDomain={[0, Math.max(3.5, ...distance)]}
          height={wide ? 330 : 200}
          cursor={shown}
          dimAfterCursor
          legend="none"
        />
      </div>
    {/snippet}

    {#snippet caption()}
      {#if shown < STEPS}
        x moves to make x·y smaller, y moves to make it larger. The small circle is the balance.
      {:else if end < 0.1 * distance[0]}
        Both players come to rest at the balance.
      {:else if growth < 1 - 1e-9}
        The path winds inwards, but it needs more than {STEPS} steps to arrive.
      {:else if growth > 1 + 1e-9}
        Each player does the right thing at every step, and together they move away{lr <= 0.1
          ? ', slowly'
          : ''}.
      {:else}
        The players circle the balance and never reach it.
      {/if}
    {/snippet}

    {#snippet position()}
      step {shown}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="x" value={fmtSigned(path[shown][0])} kind="param" />
    <Readout label="y" value={fmtSigned(path[shown][1])} kind="param" />
    <Readout label="distance after 40 steps" value={fmt(end)} kind="param" />
    <Goal
      id="m09-l02-settle"
      label="End closer than 0.10 to the balance."
      met={end < 0.1 && Math.hypot(...start) > 0.5}
      success="Only the penalty gets there. Turns stop the escape, and a smaller learning rate only slows it down."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Players move" bind:value={turns} options={TURNS} onchange={replay} />
    <Slider
      label="Learning rate"
      bind:value={lr}
      min={0.05}
      max={0.5}
      step={0.05}
      kind="param"
      format={(v) => fmt(v)}
      oninput={toEnd}
    />
    <Slider
      label="Penalty on y"
      bind:value={penalty}
      min={0}
      max={1}
      step={0.1}
      kind="param"
      format={(v) => fmt(v, 1)}
      oninput={toEnd}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-6);
    align-items: center;
  }
  .panels.is-wide {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
</style>
