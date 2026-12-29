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
    phase,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtAuto } from '@core/format';
  import { clamp, easeInOut, lerp, linspace } from '@core/math';
  import { evalPoly, lamLabel, powerOfTenLabel } from './poly';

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
  const plotH = $derived(wide ? 340 : 250);
  const chartH = $derived(wide ? 340 : 230);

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
  const C = { left: 40, right: 74, top: 10, bottom: 22 };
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
        { id: 'train', label: 'train', values: fits.train_mse[lamIndex] },
        { id: 'val', label: 'validation', values: fits.val_mse[lamIndex] },
      ];
    }
    if (!bv) return [];
    const noise = bv.noise_variance;
    return [
      { id: 'bias', label: 'bias²', values: bv.bias_sq[lamIndex] },
      { id: 'variance', label: 'variance', values: bv.variance[lamIndex] },
      {
        id: 'total',
        label: 'expected',
        values: bv.bias_sq[lamIndex].map((b, d) => b + bv!.variance[lamIndex][d] + noise),
      },
    ];
  });
  // Labels at the right end of each line, pushed apart so they never overlap.
  const endLabels = $derived.by(() => {
    const items = series
      .map((s) => ({ id: s.id, label: s.label, y: cy(s.values[MAX_DEGREE]) }))
      .sort((a, b) => a.y - b.y);
    for (let i = 1; i < items.length; i++) items[i].y = Math.max(items[i].y, items[i - 1].y + 13);
    return items;
  });
  const noiseVariance = $derived(dataset ? dataset.noise ** 2 : 0);

  // ----------------------------------------------------------------- numbers
  const trainError = $derived(fits ? fits.train_mse[lamIndex][degree] : 0);
  const valError = $derived(fits ? fits.val_mse[lamIndex][degree] : 0);
  const bestDegree = $derived(
    fits ? fits.val_mse[lamIndex].indexOf(Math.min(...fits.val_mse[lamIndex])) : 0,
  );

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
    const best = fits.val_mse[lamIndex][bestDegree];
    if (valError <= 1.5 * best)
      return `A good fit: the validation error is at or near its lowest (degree ${bestDegree}).`;
    if (degree < bestDegree)
      return 'Underfitting: the curve is too stiff to follow the pattern. Both errors are high.';
    return 'Overfitting: the training error keeps falling while the validation error climbs. The curve is fitting the noise.';
  });

  const fmtError = (v: number) =>
    v < 0.0005 ? '0.000' : v >= 100 ? fmtAuto(Math.round(v)) : v.toFixed(v < 10 ? 3 : 1);
  const uid = $props.id();

  function reset() {
    lamIndex = 0;
    showTruth = true;
    tl.reset();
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
    : 'Compare degree 1 with degree 12. In which one do the eight curves agree, and in which one is their average right?'}
  source={view === 'validation'
    ? 'lessons/m01_learning_from_data/l03_generalization/polyfit.py'
    : 'lessons/m01_learning_from_data/l03_generalization/bias_variance.py'}
  onreset={reset}
>
  <Scene timeline={tl} {ready}>
    {#snippet children()}
      <div class="layout" class:is-wide={wide} use:box.observe>
        <svg
          width={plotW}
          height={plotH}
          role="img"
          aria-label={`A polynomial of degree ${degree} fitted to 15 training points`}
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
          <line class="axis" x1={px(-1)} x2={px(1)} y1={py(0)} y2={py(0)} />
          {#each [-1, -0.5, 0.5, 1] as tick (tick)}
            <text class="tick" x={px(tick)} y={plotH - 6} text-anchor="middle">{tick}</text>
          {/each}
          {#each [-2, -1, 0, 1, 2] as tick (tick)}
            <text class="tick" x={P.left - 6} y={py(tick) + 3} text-anchor="end">{tick}</text>
          {/each}
          {#if dataset && fits}
            <g clip-path={`url(#${uid}-plot)`}>
              {#if showTruth || view === 'bias-variance'}
                <path class="truth" d={truthPath} />
              {/if}
              {#if view === 'bias-variance'}
                {#each replayPaths as d, r (r)}
                  <path class="replay" {d} />
                {/each}
                <path class="fit" d={averagePath} />
              {:else}
                <path class="fit" d={fitPath} />
                {#each dataset.val.x as x, i (i)}
                  <circle class="val" cx={px(x)} cy={py(dataset.val.y[i])} r="4" />
                {/each}
              {/if}
              {#each dataset.train.x as x, i (i)}
                <circle class="train" cx={px(x)} cy={py(dataset.train.y[i])} r="4.5" />
              {/each}
            </g>
          {/if}
        </svg>

        <svg
          width={chartW}
          height={chartH}
          role="img"
          aria-label={view === 'validation'
            ? 'Train and validation error for every degree'
            : 'Bias, variance and expected error for every degree'}
        >
          {#each [-3, -2, -1, 0, 1, 2, 3, 4] as e (e)}
            <line
              class="rule"
              x1={C.left}
              x2={chartW - C.right}
              y1={cy(10 ** e)}
              y2={cy(10 ** e)}
            />
            {#if e % 2 === 0 || wide}
              <text class="tick" x={C.left - 6} y={cy(10 ** e) + 3} text-anchor="end">
                {powerOfTenLabel(e)}
              </text>
            {/if}
          {/each}
          {#each [0, 2, 4, 6, 8, 10, 12, 14] as d (d)}
            <text class="tick" x={cx(d)} y={chartH - 6} text-anchor="middle">{d}</text>
          {/each}
          <text class="tick" x={chartW - C.right + 8} y={chartH - 6}>degree</text>
          {#if noiseVariance > 0}
            <line
              class="noise"
              x1={C.left}
              x2={chartW - C.right}
              y1={cy(noiseVariance)}
              y2={cy(noiseVariance)}
            />
            <text class="tick" x={C.left + 4} y={cy(noiseVariance) + 12}>noise</text>
          {/if}
          <line class="cursor" x1={cx(degree)} x2={cx(degree)} y1={C.top} y2={chartH - C.bottom} />
          {#each series as s (s.id)}
            <path class={`series is-${s.id}`} d={lineOf(s.values)} />
            <circle class={`dot is-${s.id}`} cx={cx(degree)} cy={cy(s.values[degree])} r="4.5" />
          {/each}
          {#each endLabels as item (item.id)}
            <text class={`end is-${item.id}`} x={chartW - C.right + 8} y={item.y + 4}>
              {item.label}
            </text>
          {/each}
        </svg>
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
      <Readout label="noise" value={bv ? fmtError(bv.noise_variance) : '–'} />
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
      <Legend
        items={[
          { kind: 'prob', label: 'average of all fits', mark: 'line' },
          { kind: 'prob', label: '8 single fits', mark: 'dash' },
          { kind: 'neutral', label: 'hidden pattern', mark: 'dash' },
        ]}
      />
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
    font-size: 10px;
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
    fill: var(--surface);
    stroke: var(--text-2);
    stroke-width: 1.75;
  }
  .noise {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 2 4;
  }
  .cursor {
    stroke: var(--text-2);
    stroke-width: 1;
  }
  .series {
    fill: none;
    stroke: var(--c-grad);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .series.is-train,
  .series.is-bias {
    stroke: color-mix(in oklab, var(--c-grad) 62%, var(--surface));
    stroke-width: 2;
    stroke-dasharray: 6 4;
  }
  .series.is-variance {
    stroke: color-mix(in oklab, var(--c-grad) 62%, var(--surface));
    stroke-width: 2;
    stroke-dasharray: 2 4;
  }
  .dot {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .end {
    fill: var(--c-grad);
    font-family: var(--font-mono);
    font-size: 11px;
  }
  .end.is-train,
  .end.is-bias,
  .end.is-variance {
    fill: color-mix(in oklab, var(--c-grad) 70%, var(--text));
  }
  .verdict {
    margin: 0;
    min-height: 2.9em;
  }
</style>
