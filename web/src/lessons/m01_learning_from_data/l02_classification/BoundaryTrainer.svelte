<!--
  Logistic regression learning a decision boundary, replayed from the training runs
  that Python exported (every step of gradient descent, three datasets, three learning rates).
  The scene is continuous: time maps to the training step, slowly at first, where most happens.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Piece, Readout, Scene, Segmented, Timeline, Tooltip, kindVar } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, fmtSigned } from '@core/format';
  import { boundarySegment, probability, sigmoid, type Model } from './logistic';

  const LESSON = 'm01_learning_from_data/l02_classification';
  const R = 1.6; // the plot shows [-R, R] on both axes
  const DATASETS = [
    { value: 'blobs', label: 'Blobs' },
    { value: 'moons', label: 'Moons' },
    { value: 'circles', label: 'Circles' },
  ] as const;
  type DatasetName = (typeof DATASETS)[number]['value'];
  const RATES = ['0.1', '1', '10'] as const;
  type Rate = (typeof RATES)[number];

  interface Points {
    x: number[];
    y: number[];
    label: number[];
  }
  interface Run {
    w0: number[];
    w1: number[];
    b: number[];
    loss: number[];
    accuracy: number[];
  }

  let datasets = $state<Record<DatasetName, Points> | null>(null);
  let runs = $state<Record<DatasetName, Record<Rate, Run>> | null>(null);
  let dataset = $state<DatasetName>('blobs');
  let rate = $state<Rate>('1');

  const tl = new Timeline({ duration: 8 });
  const uid = $props.id();

  onMount(async () => {
    [datasets, runs] = await Promise.all([
      loadData<Record<DatasetName, Points>>(LESSON, 'datasets'),
      loadData<Record<DatasetName, Record<Rate, Run>>>(LESSON, 'runs'),
    ]);
  });

  const ready = $derived(datasets !== null && runs !== null);
  const points = $derived(datasets?.[dataset] ?? null);
  const run = $derived(runs?.[dataset][rate] ?? null);
  const lastStep = $derived(run ? run.loss.length - 1 : 200);

  // Early steps change the most, so they get most of the time.
  const EASE = 1.7;
  const step = $derived(Math.min(lastStep, Math.round(lastStep * tl.progress ** EASE)));
  // The picture is the exported model at that step: nothing is interpolated.
  const model = $derived<Model>(
    run ? { w0: run.w0[step], w1: run.w1[step], b: run.b[step] } : { w0: 0, w1: 0, b: 0 },
  );
  // Before the first step both weights are 0: there is no boundary yet and nothing to judge.
  const untrained = $derived(model.w0 === 0 && model.w1 === 0);

  // ------------------------------------------------------------------ layout
  const box = new ElementSize(900, 420);
  const wide = $derived(box.width >= 700);
  const size = $derived(Math.max(240, Math.min(wide ? box.width * 0.5 : box.width, 440)));
  const chartW = $derived(wide ? box.width - size - 24 : box.width);
  const chartH = $derived(wide ? Math.min(size, 320) : 210);

  const px = (v: number) => ((v + R) / (2 * R)) * size;
  const py = (v: number) => ((R - v) / (2 * R)) * size;

  // The probability field of a linear model only changes along w, so it is one
  // linear gradient: from logit -4 to logit +4 across the boundary.
  const field = $derived.by(() => {
    const { w0, w1, b } = model;
    const n2 = w0 * w0 + w1 * w1;
    if (n2 < 1e-10) return null;
    const cx = (-b * w0) / n2;
    const cy = (-b * w1) / n2;
    const reach = 4 / n2; // logit 4 is 4 / |w| away from the boundary, along w / |w|
    return {
      x1: px(cx - reach * w0),
      y1: py(cy - reach * w1),
      x2: px(cx + reach * w0),
      y2: py(cy + reach * w1),
    };
  });
  // p(class 1) is drawn as a ramp of the probability color, from clear (0) to full (1).
  const STOPS = [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((z) => ({
    offset: (z + 4) / 8,
    strength: sigmoid(z) * 55,
  }));
  const segment = $derived(boundarySegment(model, R));
  const wrong = $derived(
    points && !untrained
      ? points.x.map(
          (x, i) => probability(model, x, points.y[i]) >= 0.5 !== (points.label[i] === 1),
        )
      : [],
  );
  const count = $derived(points ? points.x.length : 0);
  const correct = $derived(run ? Math.round(run.accuracy[step] * count) : 0);

  // ------------------------------------------------------------------- hover
  let hoverPoint = $state<number | null>(null);
  let hoverStep = $state<number | null>(null);

  function overPoints(event: PointerEvent) {
    if (!points) return;
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const mx = event.clientX - rect.left;
    const my = event.clientY - rect.top;
    let best: number | null = null;
    let bestDistance = 16;
    points.x.forEach((x, i) => {
      const d = Math.hypot(px(x) - mx, py(points.y[i]) - my);
      if (d < bestDistance) {
        bestDistance = d;
        best = i;
      }
    });
    hoverPoint = best;
  }

  function stepAt(event: PointerEvent): number {
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const share = (event.clientX - rect.left - C.left) / (chartW - C.left - C.right);
    return Math.round(Math.max(0, Math.min(1, share)) * lastStep);
  }

  /** Selecting a place on the loss curve moves the whole piece to that training step. */
  function seekStep(target: number) {
    tl.pause();
    tl.seek(tl.duration * (target / lastStep) ** (1 / EASE));
  }

  // --------------------------------------------------------------- loss chart
  const C = { left: 38, right: 12, top: 10, bottom: 38 };
  const lossMax = 1;
  const lx = (s: number) => C.left + (s / lastStep) * (chartW - C.left - C.right);
  const ly = (v: number) =>
    chartH - C.bottom - (Math.min(v, lossMax) / lossMax) * (chartH - C.top - C.bottom);
  const lossPath = $derived(
    run
      ? run.loss.map((v, s) => `${s ? 'L' : 'M'}${lx(s).toFixed(1)},${ly(v).toFixed(1)}`).join('')
      : '',
  );
  const lossSoFar = $derived(
    run
      ? run.loss
          .slice(0, step + 1)
          .map((v, s) => `${s ? 'L' : 'M'}${lx(s).toFixed(1)},${ly(v).toFixed(1)}`)
          .join('')
      : '',
  );

  const NOTES: Record<DatasetName, string> = {
    blobs: 'Two clouds that barely touch: one straight line is almost enough.',
    moons:
      'Two interleaved moons: a straight line gets most of the points and can never get all of them.',
    circles:
      'A ring around a blob: no straight line can split them, so the model stays near a coin flip. This is the limit that neural networks remove.',
  };

  function restart() {
    tl.reset();
  }

  function reset() {
    dataset = 'blobs';
    rate = '1';
    tl.reset();
  }
</script>

<Piece
  id="boundary-trainer"
  title="A boundary that moves as it trains"
  data="real"
  prompt="Press play. Then switch to Circles and press play again: the same model fails."
  source="lessons/m01_learning_from_data/l02_classification/logistic.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} speeds>
    {#snippet children()}
      <div class="layout" class:is-wide={wide} use:box.observe>
        <div class="main">
          <p class="chart-title">The data and the boundary</p>
          <div class="plot">
            <svg
              width={size}
              height={size}
              role="img"
              aria-label={`Two classes of points and the decision boundary after ${step} steps of training`}
              onpointermove={overPoints}
              onpointerleave={() => (hoverPoint = null)}
            >
              <defs>
                {#if field}
                  <linearGradient
                    id={`${uid}-field`}
                    gradientUnits="userSpaceOnUse"
                    x1={field.x1}
                    y1={field.y1}
                    x2={field.x2}
                    y2={field.y2}
                  >
                    {#each STOPS as stop (stop.offset)}
                      <stop
                        offset={stop.offset}
                        stop-color={`color-mix(in oklab, ${kindVar('prob')} ${stop.strength}%, transparent)`}
                      />
                    {/each}
                  </linearGradient>
                {/if}
              </defs>
              <rect class="frame" x="0.5" y="0.5" width={size - 1} height={size - 1} />
              {#if field}
                <rect x="1" y="1" width={size - 2} height={size - 2} fill={`url(#${uid}-field)`} />
              {/if}
              <line class="axis" x1={px(-R)} x2={px(R)} y1={py(0)} y2={py(0)} />
              <line class="axis" x1={px(0)} x2={px(0)} y1={py(-R)} y2={py(R)} />
              {#each [-1, 1] as tick (tick)}
                <text class="tick" x={px(tick)} y={py(0) + 15} text-anchor="middle">{tick}</text>
                <text class="tick" x={px(0) - 5} y={py(tick) + 4} text-anchor="end">{tick}</text>
              {/each}
              <text class="tick" x={size - 6} y={py(0) + 15} text-anchor="end">x₁</text>
              <text class="tick" x={px(0) + 6} y="15">x₂</text>
              {#if segment}
                <line
                  class="boundary"
                  x1={px(segment[0][0])}
                  y1={py(segment[0][1])}
                  x2={px(segment[1][0])}
                  y2={py(segment[1][1])}
                />
              {/if}
              {#if points}
                {#each points.x as x, i (i)}
                  {#if wrong[i]}
                    <circle class="miss" cx={px(x)} cy={py(points.y[i])} r="8" />
                  {/if}
                  <circle
                    class="point"
                    class:is-one={points.label[i] === 1}
                    class:is-hover={hoverPoint === i}
                    cx={px(x)}
                    cy={py(points.y[i])}
                    r="4.5"
                  />
                {/each}
              {/if}
            </svg>
            {#if points && hoverPoint !== null}
              {@const i = hoverPoint}
              <Tooltip x={px(points.x[i])} y={py(points.y[i])} visible bound={size}>
                class {points.label[i]} · p(class 1) = {fmt(
                  probability(model, points.x[i], points.y[i]),
                  2,
                )}{wrong[i] ? ' · wrong side' : ''}
              </Tooltip>
            {/if}
          </div>
        </div>

        <div class="side">
          <p class="chart-title">Loss at each training step</p>
          <div class="plot">
            <svg
              width={chartW}
              height={chartH}
              role="img"
              aria-label="Cross-entropy loss at every training step"
              onpointermove={(event) => (hoverStep = stepAt(event))}
              onpointerleave={() => (hoverStep = null)}
              onpointerdown={(event) => seekStep(stepAt(event))}
            >
              {#each [0, 0.25, 0.5, 0.75, 1] as tick (tick)}
                <line class="rule" x1={C.left} x2={chartW - C.right} y1={ly(tick)} y2={ly(tick)} />
                <text class="tick" x={C.left - 6} y={ly(tick) + 4} text-anchor="end">{tick}</text>
              {/each}
              {#each [0, 50, 100, 150, 200] as tick (tick)}
                <text class="tick" x={lx(tick)} y={chartH - C.bottom + 16} text-anchor="middle">
                  {tick}
                </text>
              {/each}
              <text
                class="tick"
                x={(C.left + chartW - C.right) / 2}
                y={chartH - 4}
                text-anchor="middle"
              >
                training step
              </text>
              <path class="loss is-ahead" d={lossPath} />
              <path class="loss" d={lossSoFar} />
              {#if run && hoverStep !== null}
                <line
                  class="guide"
                  x1={lx(hoverStep)}
                  x2={lx(hoverStep)}
                  y1={C.top}
                  y2={chartH - C.bottom}
                />
              {/if}
              {#if run}
                <circle class="marker" cx={lx(step)} cy={ly(run.loss[step])} r="5" />
              {/if}
            </svg>
            {#if run && hoverStep !== null}
              <Tooltip x={lx(hoverStep)} y={ly(run.loss[hoverStep])} visible bound={chartW}>
                step {hoverStep} · loss {fmt(run.loss[hoverStep], 3)} · {Math.round(
                  run.accuracy[hoverStep] * count,
                )} / {count} right
              </Tooltip>
            {/if}
          </div>
          <p class="note">{NOTES[dataset]}</p>
        </div>
      </div>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="step" value={String(step)} />
    <Readout label="loss" value={run ? fmt(run.loss[step], 3) : '–'} kind="grad" large />
    <Readout
      label="right"
      value={run && !untrained ? `${correct} / ${count}` : '–'}
      kind="prob"
      hint={!run ? '' : untrained ? 'no boundary yet' : fmtPct(run.accuracy[step], 0)}
    />
    <Readout label="w" value={`(${fmtSigned(model.w0)}, ${fmtSigned(model.w1)})`} kind="param" />
    <Readout label="b" value={fmtSigned(model.b)} kind="param" />
    <!-- A local legend: the kit's has no hollow dot, ring or ramp. -->
    <ul class="key" aria-label="Legend">
      <li>
        <svg width="14" height="14" aria-hidden="true">
          <circle class="point is-one" cx="7" cy="7" r="4.5" />
        </svg>
        class 1
      </li>
      <li>
        <svg width="14" height="14" aria-hidden="true">
          <circle class="point" cx="7" cy="7" r="4.5" />
        </svg>
        class 0
      </li>
      <li>
        <svg width="20" height="20" aria-hidden="true">
          <circle class="miss" cx="10" cy="10" r="8" />
          <circle class="point is-one" cx="10" cy="10" r="4" />
        </svg>
        on the wrong side
      </li>
      <li><span class="key-line"></span>boundary, p = 0.5</li>
      <li><span class="key-ramp"></span>p(class 1), from 0 to 1</li>
    </ul>
  {/snippet}

  {#snippet controls()}
    <Segmented label="Dataset" bind:value={dataset} options={DATASETS} onchange={restart} />
    <Segmented label="Learning rate" bind:value={rate} options={RATES} onchange={restart} />
  {/snippet}
</Piece>

<style>
  .layout {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    align-items: center;
    min-width: 0;
  }
  .layout.is-wide {
    flex-direction: row;
    align-items: flex-start;
    gap: 24px;
  }
  svg {
    display: block;
    flex: none;
  }
  .main {
    flex: none;
  }
  .side {
    min-width: 0;
  }
  .frame {
    fill: none;
    stroke: var(--line);
  }
  .axis {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .boundary {
    stroke: var(--text);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  /* Data points wear the input color. Class by shape: filled is class 1, hollow is class 0. */
  .point {
    fill: var(--surface);
    stroke: var(--c-token);
    stroke-width: 2;
  }
  .point.is-one {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 1.5;
  }
  .point.is-hover {
    stroke: var(--text);
    stroke-width: 2.5;
  }
  .miss {
    fill: none;
    stroke: var(--c-grad);
    stroke-width: 2;
  }
  .plot {
    position: relative;
    flex: none;
  }
  .chart-title {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .guide {
    stroke: var(--text-2);
    stroke-width: 1;
    stroke-dasharray: 2 3;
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
    white-space: nowrap;
  }
  .key-line {
    width: 1.1rem;
    height: 2.5px;
    border-radius: 1px;
    background: var(--text);
  }
  .key-ramp {
    width: 2rem;
    height: 0.7rem;
    border-radius: 2px;
    background: linear-gradient(
      to right,
      transparent,
      color-mix(in oklab, var(--c-prob) 55%, transparent)
    );
    box-shadow: inset 0 0 0 1px var(--line);
  }
  .rule {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .tick {
    /* A halo in the paper color keeps the labels readable over the probability field. */
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
    stroke-linejoin: round;
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .loss {
    fill: none;
    stroke: var(--c-grad);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .loss.is-ahead {
    stroke: color-mix(in oklab, var(--c-grad) 30%, transparent);
    stroke-width: 1.5;
  }
  .marker {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 4.4em;
  }
</style>
