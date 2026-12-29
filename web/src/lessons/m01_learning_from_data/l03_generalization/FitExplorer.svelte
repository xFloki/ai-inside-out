<!--
  Polynomial fits of growing degree on 15 noisy points, from the fits Python exported.

  view="validation"     the fit next to the train and validation error for every degree
  view="bias-variance"  the same model refitted on 8 replays of the training set, next to
                        bias², variance and expected error for every degree

  The scene has one step per degree, so pressing play sweeps from a flat line to a
  polynomial with one weight per training point.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ElementSize,
    Legend,
    Piece,
    Readout,
    Scene,
    Slider,
    Timeline,
    Toggle,
    Tooltip,
    phase,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtAuto } from '@core/format';
  import { clamp, easeInOut, lerp, linspace } from '@core/math';
  import { decadeLabel, evalPoly, lamLabel } from './poly';

  interface Props {
    view?: 'validation' | 'bias-variance';
  }
  let { view = 'validation' }: Props = $props();

  const LESSON = 'm01_learning_from_data/l03_generalization';
  const MAX_DEGREE = 14;

  interface Points {
    x: number[];
    y: number[];
  }
  interface Dataset {
    noise: number;
    train: Points;
    val: Points;
    truth: Points;
  }
  interface Fits {
    lams: number[];
    weights: number[][][];
    train_mse: number[][];
    val_mse: number[][];
    max_abs_weight: number[][];
  }
  interface BiasVariance {
    n_replays: number;
    noise_variance: number;
    bias_sq: number[][];
    variance: number[][];
    average_weights: number[][][];
    replays: { y: number[][]; weights: number[][][][] };
  }

  let dataset = $state<Dataset | null>(null);
  let fits = $state<Fits | null>(null);
  let bv = $state<BiasVariance | null>(null);
  const ready = $derived(
    dataset !== null && fits !== null && (view === 'validation' || bv !== null),
  );

  let lamIndex = $state(0);
  let showTruth = $state(true);

  // One step per degree: hold the fit, then bend toward the next degree.
  const tl = new Timeline({ duration: 7.5, steps: MAX_DEGREE + 1 });
  // Degree 0 has no curve to compare, so the bias-variance view opens on the straight line.
  const open = () => view === 'bias-variance' && tl.goToStep(1);
  open();
  const degree = $derived(tl.step);
  const toNext = $derived(degree < MAX_DEGREE ? easeInOut(phase(tl.stepT, 0.55, 1)) : 0);

  onMount(async () => {
    const [d, f] = await Promise.all([
      loadData<Dataset>(LESSON, 'dataset'),
      loadData<Fits>(LESSON, 'fits'),
    ]);
    dataset = d;
    fits = f;
    if (view === 'bias-variance') bv = await loadData<BiasVariance>(LESSON, 'bias_variance');
  });

  // ------------------------------------------------------------------ layout
  const box = new ElementSize(900, 340);
  const wide = $derived(box.width >= 700);
  const plotW = $derived(wide ? Math.round(box.width * 0.58) : box.width);
  const chartW = $derived(wide ? box.width - plotW - 20 : box.width);
  const plotH = $derived(wide ? 325 : 220);
  const chartH = $derived(wide ? 290 : 200);

  // ------------------------------------------------------------ the fit plot
  const X: [number, number] = [-1.06, 1.06];
  const Y: [number, number] = [-2.1, 2.1];
  const P = { left: 30, right: 8, top: 10, bottom: 22 };
  const px = (v: number) => P.left + ((v - X[0]) / (X[1] - X[0])) * (plotW - P.left - P.right);
  const py = (v: number) =>
    plotH - P.bottom - ((clamp(v, -40, 40) - Y[0]) / (Y[1] - Y[0])) * (plotH - P.top - P.bottom);

  const grid = linspace(-1, 1, 161);
  const pathOf = (ys: number[]) =>
    ys.map((y, i) => `${i ? 'L' : 'M'}${px(grid[i]).toFixed(1)},${py(y).toFixed(1)}`).join('');
  /** The curve for a table of weights at the current degree, bending toward the next degree. */
  function curveFrom(table: number[][]): string {
    const now = table[degree];
    const next = table[Math.min(MAX_DEGREE, degree + 1)];
    return pathOf(grid.map((x) => lerp(evalPoly(now, x), evalPoly(next, x), toNext)));
  }

  const fitPath = $derived(fits ? curveFrom(fits.weights[lamIndex]) : '');
  const truthPath = $derived(
    dataset
      ? dataset.truth.x
          .map(
            (x, i) => `${i ? 'L' : 'M'}${px(x).toFixed(1)},${py(dataset!.truth.y[i]).toFixed(1)}`,
          )
          .join('')
      : '',
  );
  const averagePath = $derived(bv ? curveFrom(bv.average_weights[lamIndex]) : '');
  const replayPaths = $derived(
    bv ? bv.replays.weights.map((byLam) => curveFrom(byLam[lamIndex])) : [],
  );

  // --------------------------------------------------------- the error chart
  const E: [number, number] = [-3, 4]; // powers of ten on the vertical axis
  const C = { left: 58, right: 12, top: 10, bottom: 38 };
  const cx = (d: number) => C.left + (d / MAX_DEGREE) * (chartW - C.left - C.right);
  const cy = (value: number) =>
    chartH -
    C.bottom -
    ((clamp(Math.log10(Math.max(value, 1e-12)), E[0], E[1]) - E[0]) / (E[1] - E[0])) *
      (chartH - C.top - C.bottom);
  const lineOf = (values: number[]) =>
    values.map((v, d) => `${d ? 'L' : 'M'}${cx(d).toFixed(1)},${cy(v).toFixed(1)}`).join('');

  interface Series {
    id: string;
    label: string;
    values: number[];
  }
  const series = $derived.by((): Series[] => {
    if (!fits) return [];
    if (view === 'validation') {
      return [
        { id: 'train', label: 'train error', values: fits.train_mse[lamIndex] },
        { id: 'val', label: 'validation error', values: fits.val_mse[lamIndex] },
      ];
    }
    if (!bv) return [];
    const noise = bv.noise_variance;
    return [
      { id: 'bias', label: 'bias²', values: bv.bias_sq[lamIndex] },
      { id: 'variance', label: 'variance', values: bv.variance[lamIndex] },
      {
        id: 'total',
        label: 'expected error',
        values: bv.bias_sq[lamIndex].map((b, d) => b + bv!.variance[lamIndex][d] + noise),
      },
    ];
  });
  // -------------------------------------------------------------------- hover
  let hoverDegree = $state<number | null>(null);
  let hoverPoint = $state<{ x: number; y: number; set: string } | null>(null);
  let dragging = false;

  function degreeAt(event: PointerEvent): number {
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const share = (event.clientX - rect.left - C.left) / (chartW - C.left - C.right);
    return Math.round(clamp(share, 0, 1) * MAX_DEGREE);
  }
  /** Pressing or dragging on the error chart selects that degree. */
  function overChart(event: PointerEvent) {
    hoverDegree = degreeAt(event);
    if (dragging) tl.goToStep(hoverDegree);
  }
  function pressChart(event: PointerEvent) {
    dragging = true;
    (event.currentTarget as SVGElement).setPointerCapture(event.pointerId);
    tl.goToStep(degreeAt(event));
  }

  function overPlot(event: PointerEvent) {
    if (!dataset) return;
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const mx = event.clientX - rect.left;
    const my = event.clientY - rect.top;
    const sets =
      view === 'validation'
        ? [
            { set: 'training point', points: dataset.train },
            { set: 'validation point', points: dataset.val },
          ]
        : [];
    let best: typeof hoverPoint = null;
    let bestDistance = 16;
    for (const { set, points } of sets) {
      points.x.forEach((x, i) => {
        const d = Math.hypot(px(x) - mx, py(points.y[i]) - my);
        if (d < bestDistance) {
          bestDistance = d;
          best = { x, y: points.y[i], set };
        }
      });
    }
    hoverPoint = best;
  }

  const noiseVariance = $derived(dataset ? dataset.noise ** 2 : 0);

  // ----------------------------------------------------------------- numbers
  const trainError = $derived(fits ? fits.train_mse[lamIndex][degree] : 0);
  const valError = $derived(fits ? fits.val_mse[lamIndex][degree] : 0);
  const bestDegree = $derived(
    fits ? fits.val_mse[lamIndex].indexOf(Math.min(...fits.val_mse[lamIndex])) : 0,
  );

  const globalBest = $derived(fits ? Math.min(...fits.val_mse.flat()) : 0);

  const verdict = $derived.by(() => {
    if (!fits) return 'Loading the fits…';
    if (view === 'bias-variance') {
      if (!bv) return 'Loading the replays…';
      const bias = bv.bias_sq[lamIndex][degree];
      const variance = bv.variance[lamIndex][degree];
      if (bias > 2 * variance)
        return 'High bias: the eight fits agree with each other, and they are all wrong in the same way.';
      if (variance > 2 * (bias + bv.noise_variance))
        return 'High variance: on average the fits are right, but each one chases the noise of its own training set.';
      return 'A balance: the fits are close to each other and their average is close to the pattern.';
    }
    // Judged against the best of every degree and every λ, not against this λ alone.
    const rowBest = fits.val_mse[lamIndex][bestDegree];
    if (valError <= 1.6 * globalBest)
      return `A good fit: the validation error is close to ${fmtError(globalBest)}, the lowest any setting reaches.`;
    if (degree > bestDegree)
      return 'Overfitting: the training error keeps falling while the validation error climbs. The curve is fitting the noise.';
    if (degree > 0 && rowBest > 1.6 * globalBest && valError <= 1.1 * rowBest)
      return `Underfitting: the penalty is too strong. No degree does much better at this λ, and the validation error is ${(valError / globalBest).toFixed(1)} times the best fit's.`;
    return 'Underfitting: the curve is too stiff to follow the pattern. Both errors are high.';
  });

  const fmtError = (v: number) =>
    v < 0.0005 ? '0.000' : v >= 100 ? fmtAuto(Math.round(v)) : v.toFixed(v < 10 ? 3 : 1);
  const uid = $props.id();

  function reset() {
    lamIndex = 0;
    showTruth = true;
    tl.reset();
    open();
  }
</script>

<Piece
  id={view === 'validation' ? 'fit-explorer' : 'bias-variance'}
  title={view === 'validation'
    ? 'Fit 15 points with more and more freedom'
    : 'The same model on eight versions of the training set'}
  data="real"
  prompt={view === 'validation'
    ? 'Press play and watch the two error curves part ways. Then set the degree to 14 and raise the regularization.'
    : 'Compare degree 1 with degree 12. In which one do the eight curves agree, and in which one is the average right?'}
  source={view === 'validation'
    ? 'lessons/m01_learning_from_data/l03_generalization/polyfit.py'
    : 'lessons/m01_learning_from_data/l03_generalization/bias_variance.py'}
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready}>
    {#snippet children()}
      <div class="layout" class:is-wide={wide} use:box.observe>
        <div class="main">
          <p class="chart-title">
            {view === 'validation'
              ? 'The points and the fitted curve'
              : 'Eight fits and their average'}
          </p>
          <div class="plot">
            <svg
              width={plotW}
              height={plotH}
              role="img"
              aria-label={`A polynomial of degree ${degree} fitted to 15 training points`}
              onpointermove={overPlot}
              onpointerleave={() => (hoverPoint = null)}
            >
              <defs>
                <clipPath id={`${uid}-plot`}>
                  <rect
                    x={P.left}
                    y={P.top}
                    width={Math.max(0, plotW - P.left - P.right)}
                    height={plotH - P.top - P.bottom}
                  />
                </clipPath>
              </defs>
              {#each [-2, -1, 1, 2] as tick (tick)}
                <line class="grid" x1={px(-1)} x2={px(1)} y1={py(tick)} y2={py(tick)} />
              {/each}
              <line class="axis" x1={px(-1)} x2={px(1)} y1={py(0)} y2={py(0)} />
              {#each [-1, -0.5, 0, 0.5, 1] as tick (tick)}
                <text class="tick" x={px(tick)} y={plotH - 6} text-anchor="middle">{tick}</text>
              {/each}
              {#each [-2, -1, 0, 1, 2] as tick (tick)}
                <text class="tick" x={P.left - 6} y={py(tick) + 4} text-anchor="end">{tick}</text>
              {/each}
              <text class="tick" x={px(0.75)} y={plotH - 6} text-anchor="middle">x</text>
              <text class="tick" x={P.left - 6} y={py(1.5) + 4} text-anchor="end">y</text>
              {#if dataset && fits}
                <g clip-path={`url(#${uid}-plot)`}>
                  {#if showTruth && view === 'validation'}
                    <path class="truth" d={truthPath} />
                  {/if}
                  {#if view === 'bias-variance'}
                    {#each replayPaths as d, r (r)}
                      <path class="replay" {d} />
                    {/each}
                    <path class="fit" d={averagePath} />
                    <!-- On top: at a high degree the average covers the pattern exactly. -->
                    <path class="truth is-over" d={truthPath} />
                  {:else}
                    <path class="fit" d={fitPath} />
                    {#each dataset.val.x as x, i (i)}
                      <circle class="val" cx={px(x)} cy={py(dataset.val.y[i])} r="4" />
                    {/each}
                    <!-- Only this view: the replays in the other view each have their own points. -->
                    {#each dataset.train.x as x, i (i)}
                      <circle class="train" cx={px(x)} cy={py(dataset.train.y[i])} r="4.5" />
                    {/each}
                  {/if}
                </g>
              {/if}
            </svg>
            {#if hoverPoint}
              <Tooltip x={px(hoverPoint.x)} y={py(hoverPoint.y)} visible bound={plotW}>
                {hoverPoint.set} · x = {hoverPoint.x.toFixed(2)}, y = {hoverPoint.y.toFixed(2)}
              </Tooltip>
            {/if}
          </div>
        </div>

        <div class="side">
          <p class="chart-title">
            {view === 'validation'
              ? 'Error at every degree (log scale)'
              : 'The parts of the expected error (log scale)'}
          </p>
          <div class="plot">
            <svg
              class="chart"
              width={chartW}
              height={chartH}
              role="img"
              aria-label={view === 'validation'
                ? 'Train and validation error for every degree'
                : 'Bias, variance and expected error for every degree'}
              onpointermove={overChart}
              onpointerdown={pressChart}
              onpointerup={() => (dragging = false)}
              onpointerleave={() => (hoverDegree = null)}
            >
              {#each [-3, -2, -1, 0, 1, 2, 3, 4] as e (e)}
                <line
                  class="rule"
                  x1={C.left}
                  x2={chartW - C.right}
                  y1={cy(10 ** e)}
                  y2={cy(10 ** e)}
                />
                {#if (e + 3) % 2 === 0 || wide}
                  <text class="tick" x={C.left - 6} y={cy(10 ** e) + 4} text-anchor="end">
                    {e === E[0] ? `≤ ${decadeLabel(e)}` : decadeLabel(e)}
                  </text>
                {/if}
              {/each}
              {#each [0, 2, 4, 6, 8, 10, 12, 14] as d (d)}
                <text class="tick" x={cx(d)} y={chartH - C.bottom + 16} text-anchor="middle">
                  {d}
                </text>
              {/each}
              <text
                class="tick"
                x={(C.left + chartW - C.right) / 2}
                y={chartH - 4}
                text-anchor="middle"
              >
                degree
              </text>
              {#if noiseVariance > 0}
                <line
                  class="noise"
                  x1={C.left}
                  x2={chartW - C.right}
                  y1={cy(noiseVariance)}
                  y2={cy(noiseVariance)}
                />
              {/if}
              {#if hoverDegree !== null && hoverDegree !== degree}
                <line
                  class="cursor is-hover"
                  x1={cx(hoverDegree)}
                  x2={cx(hoverDegree)}
                  y1={C.top}
                  y2={chartH - C.bottom}
                />
              {/if}
              <line
                class="cursor"
                x1={cx(degree)}
                x2={cx(degree)}
                y1={C.top}
                y2={chartH - C.bottom}
              />
              {#each series as s (s.id)}
                <path class={`series is-${s.id}`} d={lineOf(s.values)} />
                <circle
                  class={`dot is-${s.id}`}
                  cx={cx(degree)}
                  cy={cy(s.values[degree])}
                  r="4.5"
                />
              {/each}
            </svg>
            {#if hoverDegree !== null && series.length}
              <Tooltip x={cx(hoverDegree)} y={C.top + 34} visible bound={chartW}>
                degree {hoverDegree}
                {#each series as s (s.id)}
                  <br />{s.label}: {fmtError(s.values[hoverDegree])}
                {/each}
              </Tooltip>
            {/if}
          </div>
          <!-- A local legend: the three lines differ by dash pattern, which the kit's cannot show. -->
          <ul class="key" aria-label="Legend of the error chart">
            {#each series as s (s.id)}
              <li>
                <svg width="26" height="8" aria-hidden="true">
                  <line class={`series is-${s.id}`} x1="1" x2="25" y1="4" y2="4" />
                </svg>
                {s.label}
              </li>
            {/each}
            <li>
              <svg width="26" height="8" aria-hidden="true">
                <line class="noise" x1="1" x2="25" y1="4" y2="4" />
              </svg>
              noise in the data
            </li>
          </ul>
        </div>
      </div>
    {/snippet}
    {#snippet caption()}
      <p class="verdict">{verdict}</p>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label="degree"
      value={String(degree)}
      hint={degree === 0 ? '1 weight' : `${degree + 1} weights`}
      kind="param"
    />
    {#if view === 'validation'}
      <Readout label="train error" value={fmtError(trainError)} kind="grad" />
      <Readout label="validation error" value={fmtError(valError)} kind="grad" large />
      <Readout
        label="largest |weight|"
        value={fits ? fmtAuto(fits.max_abs_weight[lamIndex][degree]) : '–'}
        kind="param"
      />
      <Legend
        items={[
          { kind: 'token', label: 'training points', mark: 'dot' },
          { kind: 'neutral', label: 'validation points', mark: 'dot' },
          { kind: 'prob', label: 'fitted curve', mark: 'line' },
          { kind: 'neutral', label: 'hidden pattern', mark: 'dash' },
        ]}
      />
    {:else}
      <Readout
        label="bias²"
        value={bv ? fmtError(bv.bias_sq[lamIndex][degree]) : '–'}
        kind="grad"
      />
      <Readout
        label="variance"
        value={bv ? fmtError(bv.variance[lamIndex][degree]) : '–'}
        kind="grad"
      />
      <Readout label="noise" value={bv ? bv.noise_variance.toFixed(4) : '–'} />
      <Readout
        label="expected error"
        value={bv
          ? fmtError(
              bv.bias_sq[lamIndex][degree] + bv.variance[lamIndex][degree] + bv.noise_variance,
            )
          : '–'}
        kind="grad"
        large
      />
      <ul class="key" aria-label="Legend of the curves">
        {#each [['fit', 'average of all fits'], ['replay', '8 single fits'], ['truth is-over', 'hidden pattern']] as [mark, label] (mark)}
          <li>
            <svg width="26" height="8" aria-hidden="true">
              <line class={mark} x1="1" x2="25" y1="4" y2="4" />
            </svg>
            {label}
          </li>
        {/each}
      </ul>
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Degree"
      value={degree}
      min={0}
      max={MAX_DEGREE}
      step={1}
      kind="param"
      format={(v) => String(v)}
      oninput={(v) => tl.goToStep(v)}
    />
    <Slider
      label="Regularization λ"
      bind:value={lamIndex}
      min={0}
      max={fits ? fits.lams.length - 1 : 9}
      step={1}
      kind="param"
      format={(i) => (fits ? lamLabel(fits.lams[i]) : 'off')}
    />
    {#if view === 'validation'}
      <Toggle label="Hidden pattern" bind:checked={showTruth} />
    {/if}
  {/snippet}
</Piece>

<style>
  .layout {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    min-width: 0;
  }
  .layout.is-wide {
    flex-direction: row;
    gap: 20px;
  }
  svg {
    display: block;
    flex: none;
  }
  .grid {
    stroke: var(--grid);
    stroke-width: 1;
  }
  .truth.is-over {
    stroke: var(--text);
  }
  .axis {
    stroke: var(--text-3);
    stroke-width: 1;
  }
  .rule {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .plot {
    position: relative;
    flex: none;
  }
  .main {
    flex: none;
  }
  .side {
    min-width: 0;
  }
  .chart {
    cursor: pointer;
    touch-action: pan-y;
  }
  .chart-title {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-2) 0 0;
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
  .truth {
    fill: none;
    stroke: var(--text-2);
    stroke-width: 1.5;
    stroke-dasharray: 5 5;
  }
  .fit {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .replay {
    fill: none;
    stroke: color-mix(in oklab, var(--c-prob) 45%, transparent);
    stroke-width: 1.25;
  }
  .train {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 1.5;
  }
  .val {
    fill: var(--c-neutral);
    stroke: var(--surface);
    stroke-width: 1.5;
  }
  .noise {
    stroke: var(--text-2);
    stroke-width: 1;
  }
  .cursor {
    stroke: var(--text-2);
    stroke-width: 1;
  }
  .cursor.is-hover {
    stroke-dasharray: 2 3;
  }
  .series {
    fill: none;
    stroke: var(--c-grad);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .series.is-train,
  .series.is-bias {
    stroke: color-mix(in oklab, var(--c-grad) 85%, var(--surface));
    stroke-width: 2;
    stroke-dasharray: 6 4;
  }
  .series.is-variance {
    stroke: color-mix(in oklab, var(--c-grad) 85%, var(--surface));
    stroke-width: 2;
    stroke-dasharray: 2 4;
  }
  .dot {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .verdict {
    margin: 0;
    min-height: 4.4em;
  }
</style>
