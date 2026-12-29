<!--
  Logistic regression learning a decision boundary, replayed from the training runs
  that Python exported (every step of gradient descent, three datasets, three learning rates).
  The scene is continuous: time maps to the training step, slowly at first, where most happens.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Scene, Segmented, Timeline, kindVar } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, fmtSigned } from '@core/format';
  import { lerp } from '@core/math';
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
  const position = $derived(lastStep * tl.progress ** 2);
  const step = $derived(Math.round(position));
  const model = $derived.by((): Model => {
    if (!run) return { w0: 0, w1: 0, b: 0 };
    const i = Math.min(lastStep - 1, Math.floor(position));
    const t = position - i;
    return {
      w0: lerp(run.w0[i], run.w0[i + 1], t),
      w1: lerp(run.w1[i], run.w1[i + 1], t),
      b: lerp(run.b[i], run.b[i + 1], t),
    };
  });

  // ------------------------------------------------------------------ layout
  const box = new ElementSize(900, 420);
  const wide = $derived(box.width >= 700);
  const size = $derived(Math.max(240, Math.min(wide ? box.width * 0.5 : box.width, 440)));
  const chartW = $derived(wide ? box.width - size - 24 : box.width);
  const chartH = $derived(wide ? Math.min(size, 300) : 180);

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
  const STOPS = [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((z) => {
    const p = sigmoid(z);
    return {
      offset: (z + 4) / 8,
      kind: p < 0.5 ? 'neg' : 'pos',
      strength: Math.abs(2 * p - 1) * 46,
    };
  });
  const segment = $derived(boundarySegment(model, R));
  const wrong = $derived(
    points
      ? points.x.map(
          (x, i) => probability(model, x, points.y[i]) >= 0.5 !== (points.label[i] === 1),
        )
      : [],
  );

  // --------------------------------------------------------------- loss chart
  const C = { left: 34, right: 12, top: 10, bottom: 22 };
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
    blobs: 'Two clouds with a gap between them: one straight line is enough.',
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
  prompt="Press play. Then switch to Circles and watch the same model fail."
  source="lessons/m01_learning_from_data/l02_classification/logistic.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} speeds>
    {#snippet children()}
      <div class="layout" class:is-wide={wide} use:box.observe>
        <svg
          width={size}
          height={size}
          role="img"
          aria-label={`Two classes of points and the decision boundary after ${step} steps of training`}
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
                    stop-color={`color-mix(in oklab, ${kindVar(stop.kind as 'neg' | 'pos')} ${stop.strength}%, transparent)`}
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
              <circle
                class="point"
                class:is-one={points.label[i] === 1}
                class:is-wrong={wrong[i]}
                cx={px(x)}
                cy={py(points.y[i])}
                r="4.5"
              />
            {/each}
          {/if}
        </svg>

        <div class="side">
          <svg
            width={chartW}
            height={chartH}
            role="img"
            aria-label="Cross-entropy loss at every training step"
          >
            {#each [0, 0.25, 0.5, 0.75, 1] as tick (tick)}
              <line class="rule" x1={C.left} x2={chartW - C.right} y1={ly(tick)} y2={ly(tick)} />
              <text class="tick" x={C.left - 6} y={ly(tick) + 3} text-anchor="end">{tick}</text>
            {/each}
            {#each [0, 50, 100, 150, 200] as tick (tick)}
              <text class="tick" x={lx(tick)} y={chartH - 6} text-anchor="middle">{tick}</text>
            {/each}
            <text class="tick" x={chartW - C.right} y={C.top + 8} text-anchor="end">
              loss at each training step
            </text>
            <path class="loss is-ahead" d={lossPath} />
            <path class="loss" d={lossSoFar} />
            {#if run}
              <circle class="marker" cx={lx(step)} cy={ly(run.loss[step])} r="5" />
            {/if}
          </svg>
          <p class="note">{NOTES[dataset]}</p>
        </div>
      </div>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="step" value={String(step)} />
    <Readout label="loss" value={run ? fmt(run.loss[step], 3) : '–'} kind="grad" large />
    <Readout label="accuracy" value={run ? fmtPct(run.accuracy[step], 0) : '–'} kind="prob" />
    <Readout label="w" value={`(${fmtSigned(model.w0)}, ${fmtSigned(model.w1)})`} kind="param" />
    <Readout label="b" value={fmtSigned(model.b)} kind="param" />
    <Legend
      items={[
        { kind: 'neg', label: 'class 0', mark: 'dot' },
        { kind: 'pos', label: 'class 1', mark: 'dot' },
        { kind: 'neutral', label: 'boundary, p = 0.5', mark: 'line' },
      ]}
    />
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
  .point {
    fill: var(--c-neg);
    stroke: var(--surface);
    stroke-width: 1.5;
  }
  .point.is-one {
    fill: var(--c-pos);
  }
  .point.is-wrong {
    stroke: var(--text);
    stroke-width: 2;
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
