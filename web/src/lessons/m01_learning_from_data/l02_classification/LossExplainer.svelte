<!--
  One prediction at a time: the logit z goes through the sigmoid to become a probability,
  and the cross-entropy charges -log of the probability given to the true class.
-->
<script lang="ts">
  import { ElementSize, Grip, Legend, Piece, Readout, Segmented, Slider, kindVar } from '@kit';
  import { fmt, fmtSigned } from '@core/format';
  import { clamp, lerp, linspace } from '@core/math';
  import { pointLoss, sigmoid } from './logistic';

  const Z: [number, number] = [-6, 6];
  const LOSS_MAX = 6;
  const PAD = { left: 32, right: 10, top: 22, bottom: 38 };

  let z = $state(1.5);
  let label = $state<0 | 1>(1);

  const box = new ElementSize(640, 220);
  const two = $derived(box.width >= 520);
  const chartW = $derived(two ? (box.width - 20) / 2 : box.width);
  const chartH = 224;

  const sx = (v: number) =>
    PAD.left + ((v - Z[0]) / (Z[1] - Z[0])) * (chartW - PAD.left - PAD.right);
  const sy = (v: number, max: number) =>
    chartH - PAD.bottom - (Math.min(v, max) / max) * (chartH - PAD.top - PAD.bottom);

  const zs = linspace(Z[0], Z[1], 121);
  const pathOf = (f: (v: number) => number, max: number) =>
    zs.map((v, i) => `${i ? 'L' : 'M'}${sx(v).toFixed(1)},${sy(f(v), max).toFixed(1)}`).join('');
  const sigmoidPath = $derived(pathOf(sigmoid, 1));
  const lossPath = $derived(pathOf((v) => pointLoss(sigmoid(v), label), LOSS_MAX));

  const p = $derived(sigmoid(z));
  const loss = $derived(pointLoss(p, label));
  const pTrue = $derived(label === 1 ? p : 1 - p);

  const verdict = $derived.by(() => {
    const right = p >= 0.5 === (label === 1);
    const sure = Math.abs(z) >= 2;
    if (Math.abs(z) < 0.05)
      return 'On the boundary the model says 50%, and the loss is ln 2 ≈ 0.69 whatever the true class is.';
    if (right && sure)
      return 'Confident and right: the loss is close to 0, and pushing further gains almost nothing.';
    if (right)
      return 'Right, but not sure: there is still loss to remove by moving away from the boundary.';
    if (sure)
      return 'Confident and wrong: the loss grows by about 1 for every extra unit of logit, without limit.';
    return 'Wrong, but not by much: a small move across the boundary fixes it.';
  });

  /** Pressing or dragging on either chart sets the logit. */
  function setFrom(event: PointerEvent) {
    if (event.type === 'pointermove' && !(event.buttons & 1)) return;
    touched = true;
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const share = (event.clientX - rect.left - PAD.left) / (chartW - PAD.left - PAD.right);
    z = Math.round(clamp(lerp(Z[0], Z[1], share), Z[0], Z[1]) * 10) / 10;
  }

  let touched = $state(false);

  function reset() {
    z = 1.5;
    label = 1;
  }
</script>

<Piece
  id="loss-explainer"
  title="One prediction, one loss"
  data="real"
  prompt="Set the true class to 0 and drag the logit up to 6, with the slider or on a chart. How much does being confidently wrong cost?"
  source="lessons/m01_learning_from_data/l02_classification/logistic.py"
  width="text"
  grid={false}
  onreset={reset}
>
  <div class="charts" class:is-two={two} use:box.observe>
    <svg
      width={chartW}
      height={chartH}
      role="img"
      onpointerdown={setFrom}
      onpointermove={setFrom}
      aria-label={`The sigmoid curve. At logit ${fmt(z)} the probability of class 1 is ${fmt(p)}`}
    >
      <text class="title" x={PAD.left} y="12">probability of class 1 = σ(z)</text>
      {#each [0, 0.5, 1] as tick (tick)}
        <line
          class="rule"
          x1={PAD.left}
          x2={chartW - PAD.right}
          y1={sy(tick, 1)}
          y2={sy(tick, 1)}
        />
        <text class="tick" x={PAD.left - 6} y={sy(tick, 1) + 4} text-anchor="end">{tick}</text>
      {/each}
      {#each [-6, -3, 0, 3, 6] as tick (tick)}
        <text class="tick" x={sx(tick)} y={chartH - PAD.bottom + 18} text-anchor="middle">
          {tick}
        </text>
      {/each}
      <text
        class="tick"
        x={(PAD.left + chartW - PAD.right) / 2}
        y={chartH - 4}
        text-anchor="middle"
      >
        logit z
      </text>
      <line class="cursor" x1={sx(z)} x2={sx(z)} y1={PAD.top} y2={chartH - PAD.bottom} />
      <path class="curve is-prob" d={sigmoidPath} />
      <circle class="dot is-prob" cx={sx(z)} cy={sy(p, 1)} r="5" />
      <Grip x={sx(z)} y={sy(p, 1)} axis="x" r={6} color={kindVar('prob')} used={touched} />
    </svg>
    <svg
      width={chartW}
      height={chartH}
      role="img"
      onpointerdown={setFrom}
      onpointermove={setFrom}
      aria-label={`The loss for true class ${label}. At logit ${fmt(z)} it is ${fmt(loss)}`}
    >
      <text class="title" x={PAD.left} y="12">loss when the true class is {label}</text>
      {#each [0, 2, 4, 6] as tick (tick)}
        <line
          class="rule"
          x1={PAD.left}
          x2={chartW - PAD.right}
          y1={sy(tick, LOSS_MAX)}
          y2={sy(tick, LOSS_MAX)}
        />
        <text class="tick" x={PAD.left - 6} y={sy(tick, LOSS_MAX) + 4} text-anchor="end">
          {tick}
        </text>
      {/each}
      {#each [-6, -3, 0, 3, 6] as tick (tick)}
        <text class="tick" x={sx(tick)} y={chartH - PAD.bottom + 18} text-anchor="middle">
          {tick}
        </text>
      {/each}
      <text
        class="tick"
        x={(PAD.left + chartW - PAD.right) / 2}
        y={chartH - 4}
        text-anchor="middle"
      >
        logit z
      </text>
      <line class="cursor" x1={sx(z)} x2={sx(z)} y1={PAD.top} y2={chartH - PAD.bottom} />
      <path class="curve is-loss" d={lossPath} />
      <circle class="dot is-loss" cx={sx(z)} cy={sy(loss, LOSS_MAX)} r="5" />
      <Grip
        x={sx(z)}
        y={sy(loss, LOSS_MAX)}
        axis="x"
        r={6}
        color={kindVar('grad')}
        used={touched}
      />
    </svg>
  </div>
  <p class="verdict">{verdict}</p>

  {#snippet readout()}
    <Readout label="logit z" value={fmtSigned(z)} kind="vector" />
    <Readout label="p(class 1)" value={fmt(p, 3)} kind="prob" />
    <Readout label="p(true class)" value={fmt(pTrue, 3)} kind="prob" />
    <Readout label="loss" value={fmt(loss, 3)} kind="grad" large hint="−ln p(true class)" />
    <Legend
      items={[
        { kind: 'prob', label: 'probability', mark: 'line' },
        { kind: 'grad', label: 'loss', mark: 'line' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Logit z = w·x + b"
      bind:value={z}
      min={-6}
      max={6}
      step={0.1}
      kind="vector"
      format={(v) => fmtSigned(v, 1)}
      width="16rem"
    />
    <Segmented
      label="True class"
      bind:value={label}
      options={[
        { value: 1, label: '1' },
        { value: 0, label: '0' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .charts {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
  }
  .charts.is-two {
    flex-direction: row;
    gap: 20px;
  }
  svg {
    display: block;
    cursor: pointer;
    touch-action: pan-y;
    flex: none;
  }
  .title,
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .title {
    fill: var(--text-2);
  }
  .rule {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .cursor {
    stroke: var(--text-2);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  .curve {
    fill: none;
    stroke-width: 2.5;
  }
  .curve.is-prob {
    stroke: var(--c-prob);
  }
  .curve.is-loss {
    stroke: var(--c-grad);
  }
  .dot {
    stroke: var(--surface);
    stroke-width: 2;
  }
  .dot.is-prob {
    fill: var(--c-prob);
  }
  .dot.is-loss {
    fill: var(--c-grad);
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 2.9em;
  }
</style>
