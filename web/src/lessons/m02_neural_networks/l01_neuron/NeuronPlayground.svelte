<!--
  NeuronPlayground: one neuron with two inputs. The learner drags the weight
  arrow (or uses the sliders), and sees the line the neuron draws, its output
  over the whole plane, and the arithmetic for one selected point.

  Data: gates.json and points.json, written by
  lessons/m02_neural_networks/l01_neuron/export.py. The arithmetic runs live
  in neuron.ts, which is tested against the same export.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Segmented, Button, Readout, ElementSize, Grip, kindVar } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import Plane from '../_shared/Plane.svelte';
  import ClassLegend from '../_shared/ClassLegend.svelte';
  import {
    ACTIVATIONS,
    classify,
    countCorrect,
    decisionSegment,
    perceptronPass,
    weightedSum,
    type ActivationName,
  } from './neuron';

  const LESSON = 'm02_neural_networks/l01_neuron';
  type Task = 'and' | 'or' | 'xor' | 'clusters';

  interface Gates {
    inputs: number[][];
    gates: Record<'and' | 'or' | 'xor', { targets: number[] }>;
  }
  interface Points {
    points: { x: number[][]; y: number[] };
  }

  const TASKS: { value: Task; label: string }[] = [
    { value: 'and', label: 'AND' },
    { value: 'or', label: 'OR' },
    { value: 'xor', label: 'XOR' },
    { value: 'clusters', label: 'Two clusters' },
  ];
  const ACTIVATION_OPTIONS: { value: ActivationName; label: string }[] = [
    { value: 'step', label: 'Step' },
    { value: 'sigmoid', label: 'Sigmoid' },
    { value: 'tanh', label: 'Tanh' },
    { value: 'relu', label: 'ReLU' },
  ];
  /** Output range painted from the surface color (lo) to full color (hi). */
  const RANGE: Record<ActivationName, [number, number]> = {
    step: [0, 1],
    sigmoid: [0, 1],
    tanh: [-1, 1],
    relu: [0, 2],
  };
  const START = { w1: 1, w2: -0.5, b: -1.5 };
  const W_MAX = 3;
  const GRID = 96;
  /** The step activation paints half the plane: stop its ramp short of the full color. */
  const FIELD_STRENGTH = 0.6;

  let gates = $state<Gates | null>(null);
  let clusters = $state<Points | null>(null);
  let task = $state<Task>('and');
  let activation = $state<ActivationName>('step');
  let w1 = $state(START.w1);
  let w2 = $state(START.w2);
  let b = $state(START.b);
  let selected = $state(3);
  let passes = $state(0);
  let lastMistakes = $state<number | null>(null);

  const box = new ElementSize(360, 360);
  const size = $derived(Math.min(440, Math.max(240, box.width)));

  onMount(async () => {
    [gates, clusters] = await Promise.all([
      loadData<Gates>(LESSON, 'gates'),
      loadData<Points>(LESSON, 'points'),
    ]);
  });

  const isGate = $derived(task !== 'clusters');
  const domain = $derived<[number, number]>(isGate ? [-1, 2] : [-1.5, 1.5]);
  /** Data units of arrow per unit of weight, so the arrow always fits in the plane. */
  const arrowScale = $derived(isGate ? 0.3 : 0.45);
  const ticks = $derived(isGate ? [0, 1] : [-1, 0, 1]);

  const xs = $derived<number[][]>(
    !gates || !clusters ? [] : task === 'clusters' ? clusters.points.x : gates.inputs,
  );
  const ys = $derived<number[]>(
    !gates || !clusters ? [] : task === 'clusters' ? clusters.points.y : gates.gates[task].targets,
  );
  const flat = $derived(xs.flat());
  const w = $derived([w1, w2]);

  const correct = $derived(countCorrect(xs, ys, w, b));
  const solved = $derived(xs.length > 0 && correct === xs.length);
  const point = $derived(xs[Math.min(selected, xs.length - 1)] ?? [0, 0]);
  const target = $derived(ys[Math.min(selected, ys.length - 1)] ?? 0);
  const z = $derived(weightedSum(point, w, b));
  const a = $derived(ACTIVATIONS[activation](z));
  const says = $derived(classify(point, w, b));

  // The neuron's output at every cell of the plane, top row first.
  const field = $derived.by(() => {
    const [lo, hi] = domain;
    const cell = (hi - lo) / GRID;
    const f = ACTIVATIONS[activation];
    const values = new Float64Array(GRID * GRID);
    for (let row = 0; row < GRID; row++) {
      const y = hi - (row + 0.5) * cell;
      for (let col = 0; col < GRID; col++) {
        values[row * GRID + col] = f(w1 * (lo + (col + 0.5) * cell) + w2 * y + b);
      }
    }
    return values;
  });
  const segment = $derived(decisionSegment(w, b, domain[0], domain[1]));

  function setTask(next: Task) {
    task = next;
    selected = next === 'clusters' ? 0 : 3;
    passes = 0;
    lastMistakes = null;
  }

  function reset() {
    w1 = START.w1;
    w2 = START.w2;
    b = START.b;
    activation = 'step';
    setTask('and');
  }

  function zero() {
    w1 = 0;
    w2 = 0;
    b = 0;
    passes = 0;
    lastMistakes = null;
  }

  /** Moves the selection to the next or previous point, wrapping around. */
  function stepPoint(by: number) {
    if (xs.length === 0) return;
    selected = (Math.min(selected, xs.length - 1) + by + xs.length) % xs.length;
  }

  function selectKey(event: KeyboardEvent, i: number) {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    selected = i;
  }

  function learn() {
    const next = perceptronPass(xs, ys, w, b);
    w1 = clamp(next.w[0], -W_MAX, W_MAX);
    w2 = clamp(next.w[1], -W_MAX, W_MAX);
    b = clamp(next.b, -W_MAX * 2, W_MAX * 2);
    passes += 1;
    lastMistakes = next.mistakes;
  }

  // ---- dragging the weight arrow ----
  let dragging = $state(false);
  let touched = $state(false);
  let planeEl: HTMLDivElement | undefined = $state();

  function dragTo(event: PointerEvent) {
    if (!planeEl) return;
    const rect = planeEl.getBoundingClientRect();
    const span = domain[1] - domain[0];
    const x = domain[0] + ((event.clientX - rect.left) / rect.width) * span;
    const y = domain[1] - ((event.clientY - rect.top) / rect.height) * span;
    w1 = clamp(Math.round((x / arrowScale) * 20) / 20, -W_MAX, W_MAX);
    w2 = clamp(Math.round((y / arrowScale) * 20) / 20, -W_MAX, W_MAX);
    lastMistakes = null;
  }
  function onpointerdown(event: PointerEvent) {
    dragging = touched = true;
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
    dragTo(event);
  }
  function onpointermove(event: PointerEvent) {
    if (dragging) dragTo(event);
  }
  function onpointerup() {
    dragging = false;
  }
  function onkeydown(event: KeyboardEvent) {
    const stepSize = event.shiftKey ? 0.5 : 0.1;
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-stepSize, 0],
      ArrowRight: [stepSize, 0],
      ArrowUp: [0, stepSize],
      ArrowDown: [0, -stepSize],
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    w1 = clamp(Math.round((w1 + move[0]) * 100) / 100, -W_MAX, W_MAX);
    w2 = clamp(Math.round((w2 + move[1]) * 100) / 100, -W_MAX, W_MAX);
    lastMistakes = null;
  }

  const sign = (v: number) => (v < 0 ? '−' : '+');
  /** A weight inside a product: negative values get parentheses. */
  const inProduct = (v: number) => (v < 0 ? `(${fmt(v)})` : fmt(v));
  const fmtOut = (v: number) => fmt(v, activation === 'step' ? 0 : 2);
  const edgeWidth = (weight: number) => 1 + (Math.abs(weight) / W_MAX) * 4;
  const prompt =
    'Choose AND (1 only when both inputs are 1) and drag the tip of the blue arrow `w` until all four points are right. Then try XOR (1 when exactly one is).';
</script>

<Piece
  id="neuron"
  title="One neuron, two inputs"
  data="real"
  {prompt}
  names={{ w: kindVar('param') }}
  source="lessons/m02_neural_networks/l01_neuron/neuron.py"
  onreset={reset}
  grid={false}
>
  <div class="layout">
    <div class="plane-col" use:box.observe>
      <div bind:this={planeEl} class="plane-wrap" style:width={`${size}px`}>
        <Plane
          interactive
          {size}
          {domain}
          {ticks}
          label="The input plane. Color shows the neuron's output at each point; the line is where its weighted sum is zero."
          field={{
            values: field,
            size: GRID,
            lo: RANGE[activation][0],
            hi: RANGE[activation][1],
            token: '--c-prob',
            strength: FIELD_STRENGTH,
          }}
          points={flat}
          labels={ys}
          radius={isGate ? 7 : 4.5}
          {selected}
          onselect={(i) => (selected = i)}
        >
          {#snippet overlay(sx, sy)}
            {#if segment}
              <line
                class="boundary"
                x1={sx(segment[0][0])}
                y1={sy(segment[0][1])}
                x2={sx(segment[1][0])}
                y2={sy(segment[1][1])}
              />
            {/if}
            <line
              class="arrow"
              x1={sx(0)}
              y1={sy(0)}
              x2={sx(w1 * arrowScale)}
              y2={sy(w2 * arrowScale)}
            />
            <circle class="origin" cx={sx(0)} cy={sy(0)} r="3" />
            <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
            <g
              class="handle"
              class:is-dragging={dragging}
              role="slider"
              tabindex="0"
              aria-label="Weight vector. Arrow keys change w1 and w2."
              aria-valuenow={w1}
              aria-valuetext={`w1 ${fmt(w1)}, w2 ${fmt(w2)}`}
              {onpointerdown}
              {onpointermove}
              {onpointerup}
              onpointercancel={onpointerup}
              {onkeydown}
            >
              <Grip
                x={sx(w1 * arrowScale)}
                y={sy(w2 * arrowScale)}
                color={kindVar('param')}
                used={touched}
              />
              <circle class="grab" cx={sx(w1 * arrowScale)} cy={sy(w2 * arrowScale)} r="18" />
              <!-- An arrowhead whose point is the tip of the vector. At w = 0 there is no direction. -->
              {#if w1 === 0 && w2 === 0}
                <circle class="tip" cx={sx(0)} cy={sy(0)} r="8" />
              {:else}
                <path
                  class="tip"
                  d="M 2 0 L -14 -8 L -14 8 Z"
                  transform={`translate(${sx(w1 * arrowScale)} ${sy(w2 * arrowScale)}) rotate(${(Math.atan2(-w2, w1) * 180) / Math.PI})`}
                />
              {/if}
            </g>
            <text class="arrow-label" x={sx(w1 * arrowScale) + 20} y={sy(w2 * arrowScale) - 14}>
              w
            </text>
          {/snippet}
        </Plane>
      </div>
      <ClassLegend
        one="target 1"
        zero="target 0"
        field="output a"
        low={String(RANGE[activation][0])}
        high={activation === 'relu' ? '2+' : String(RANGE[activation][1])}
        strength={FIELD_STRENGTH}
      />
    </div>

    <div class="calc-col">
      <svg
        class="diagram"
        viewBox="0 0 340 190"
        role="img"
        aria-label="The neuron's computation for the selected point"
      >
        <!-- edges: inputs to the sum -->
        <line
          class="edge"
          class:is-neg={w1 < 0}
          x1="52"
          y1="48"
          x2="150"
          y2="92"
          stroke-width={edgeWidth(w1)}
        />
        <line
          class="edge"
          class:is-neg={w2 < 0}
          x1="52"
          y1="142"
          x2="150"
          y2="98"
          stroke-width={edgeWidth(w2)}
        />
        <line class="edge is-bias" x1="176" y1="30" x2="176" y2="70" />
        <line class="wire" x1="202" y1="95" x2="226" y2="95" />
        <line class="wire" x1="270" y1="95" x2="286" y2="95" />

        <text class="w-label" x="96" y="56">× {fmt(w1)}</text>
        <text class="w-label" x="96" y="146">× {fmt(w2)}</text>
        <text class="w-label" x="176" y="22" text-anchor="middle">b = {fmt(b)}</text>

        <!-- inputs -->
        <circle class="node is-input" cx="30" cy="48" r="22" />
        <text class="node-name" x="30" y="14" text-anchor="middle">x1</text>
        <text class="node-value" class:is-long={!isGate} x="30" y="53" text-anchor="middle">
          {fmt(point[0], isGate ? 0 : 2)}
        </text>
        <circle class="node is-input" cx="30" cy="142" r="22" />
        <text class="node-name" x="30" y="182" text-anchor="middle">x2</text>
        <text class="node-value" class:is-long={!isGate} x="30" y="147" text-anchor="middle">
          {fmt(point[1], isGate ? 0 : 2)}
        </text>

        <!-- weighted sum -->
        <circle class="node is-sum" cx="176" cy="95" r="26" />
        <text class="node-value" x="176" y="100" text-anchor="middle">{fmt(z)}</text>
        <text class="node-name" x="176" y="140" text-anchor="middle">z</text>

        <!-- activation -->
        <rect class="node is-act" x="226" y="77" width="44" height="36" rx="6" />
        <text class="node-name is-on" x="248" y="99" text-anchor="middle">f</text>
        <text class="node-name" x="248" y="130" text-anchor="middle">{activation}</text>

        <!-- output -->
        <text class="node-name" x="310" y="76" text-anchor="middle">a</text>
        <text class="out-value" x="310" y="101" text-anchor="middle">{fmtOut(a)}</text>
      </svg>

      <p class="sum">
        z = <b class="tok">{fmt(point[0], isGate ? 0 : 2)}</b>·<b class="par">{inProduct(w1)}</b> +
        <b class="tok">{fmt(point[1], isGate ? 0 : 2)}</b>·<b class="par">{inProduct(w2)}</b>
        {sign(b)}
        <b class="par">{fmt(Math.abs(b))}</b> = <b>{fmt(z)}</b>
      </p>
      <p class="verdict" class:is-right={says === target}>
        z is {z >= 0 ? 'at or above' : 'below'} 0, so the neuron says {says}. The target is {target}:
        {says === target ? 'right' : 'wrong'}.
      </p>

      {#if isGate}
        <table class="truth">
          <thead>
            <tr><th>x1</th><th>x2</th><th>z</th><th>says</th><th>target</th><th>right?</th></tr>
          </thead>
          <tbody>
            {#each xs as x, i (i)}
              {@const zi = weightedSum(x, w, b)}
              {@const ok = classify(x, w, b) === ys[i]}
              <tr
                class:is-selected={i === selected}
                tabindex="0"
                aria-label={`Show the arithmetic for inputs ${x[0]}, ${x[1]}`}
                onclick={() => (selected = i)}
                onkeydown={(e) => selectKey(e, i)}
              >
                <td>{x[0]}</td>
                <td>{x[1]}</td>
                <td>{fmt(zi)}</td>
                <td>{classify(x, w, b)}</td>
                <td>{ys[i]}</td>
                <td class="mark" class:is-ok={ok}>{ok ? '✓' : '✗'}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {:else}
        <div class="stepper">
          <Button variant="quiet" onclick={() => stepPoint(-1)}>Previous point</Button>
          <Button variant="quiet" onclick={() => stepPoint(1)}>Next point</Button>
          <span class="hint">point {Math.min(selected, xs.length - 1) + 1} of {xs.length}</span>
        </div>
        <p class="hint">Or click a point on the plane to see its arithmetic.</p>
      {/if}
    </div>
  </div>

  {#snippet readout()}
    <Readout
      label="points right"
      value={`${correct} / ${xs.length}`}
      hint={solved ? 'solved' : undefined}
      large
    />
    <Readout label="weighted sum z" value={fmt(z)} kind="vector" />
    <Readout label="output a" value={fmtOut(a)} kind="prob" />
    {#if passes > 0}
      <Readout
        label="perceptron passes"
        value={String(passes)}
        hint={lastMistakes === null
          ? undefined
          : `${lastMistakes} ${lastMistakes === 1 ? 'correction' : 'corrections'} in the last one`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Task" value={task} options={TASKS} onchange={setTask} />
    <Segmented label="Activation" bind:value={activation} options={ACTIVATION_OPTIONS} />
    <Slider
      label="w1"
      bind:value={w1}
      min={-W_MAX}
      max={W_MAX}
      step={0.05}
      kind="param"
      width="9rem"
    />
    <Slider
      label="w2"
      bind:value={w2}
      min={-W_MAX}
      max={W_MAX}
      step={0.05}
      kind="param"
      width="9rem"
    />
    <Slider
      label="bias b"
      bind:value={b}
      min={-W_MAX}
      max={W_MAX}
      step={0.05}
      kind="param"
      width="9rem"
    />
    <div class="actions">
      <Button variant="quiet" onclick={learn} disabled={xs.length === 0}>
        One pass of the perceptron rule
      </Button>
      <Button variant="quiet" onclick={zero}>Set weights to zero</Button>
    </div>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .plane-col {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  .plane-wrap {
    margin-inline: auto;
  }
  .calc-col {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }
  @media (max-width: 46rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  /* On a phone the plane and the controls must stay within one screen of each other:
     the z line and the table say what the diagram says. */
  @media (max-width: 34rem) {
    .diagram {
      display: none;
    }
  }
  .actions,
  .stepper {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
  }

  .boundary {
    stroke: var(--text);
    stroke-width: 2;
  }
  .arrow {
    stroke: var(--c-param);
    stroke-width: 3;
    stroke-linecap: round;
  }
  .origin {
    fill: var(--c-param);
  }
  .grab {
    fill: transparent;
    cursor: grab;
  }
  .tip {
    fill: var(--c-param);
    stroke: var(--surface);
    stroke-width: 2;
    pointer-events: none;
  }
  .handle {
    outline: none;
  }
  .handle:focus-visible .tip,
  .handle.is-dragging .tip {
    stroke: var(--text);
  }
  .handle.is-dragging .grab {
    cursor: grabbing;
  }
  .arrow-label {
    font-family: var(--font-mono);
    font-size: 1rem;
    font-weight: 700;
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 2.5px;
    stroke-linejoin: round;
    pointer-events: none;
  }

  .diagram {
    width: 100%;
    max-width: 26rem;
    height: auto;
    font-family: var(--font-mono);
  }
  .edge {
    stroke: var(--c-param);
    stroke-linecap: round;
  }
  .edge.is-neg {
    stroke-dasharray: 2 7;
  }
  .edge.is-bias {
    stroke-width: 2;
  }
  .wire {
    stroke: var(--text-3);
    stroke-width: 1.5;
  }
  .node {
    fill: var(--surface);
    stroke-width: 2;
  }
  .node.is-input {
    stroke: var(--c-token);
  }
  .node.is-sum {
    stroke: var(--c-vector);
  }
  .node.is-act {
    stroke: var(--text-3);
  }
  .node-name {
    font-size: 12px;
    fill: var(--text-2);
  }
  .node-name.is-on {
    font-size: 14px;
    font-style: italic;
    fill: var(--text);
  }
  .node-value {
    font-size: 14px;
    font-weight: 600;
    fill: var(--text);
  }
  .node-value.is-long {
    font-size: 11.5px;
  }
  .out-value {
    font-size: 17px;
    font-weight: 700;
    fill: var(--text);
  }
  .w-label {
    font-size: 12px;
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
  }

  .sum,
  .verdict,
  .hint {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    line-height: 1.6;
  }
  .sum b {
    color: var(--text);
    font-weight: 600;
  }
  .sum .tok {
    box-shadow: inset 0 -2px 0 var(--c-token);
  }
  .sum .par {
    box-shadow: inset 0 -2px 0 var(--c-param);
  }
  .verdict {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }

  .truth {
    width: 100%;
    max-width: 22rem;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  .truth th {
    font-weight: 400;
    color: var(--text-3);
    text-align: right;
    padding: var(--sp-1) var(--sp-2);
    border-bottom: 1px solid var(--line);
  }
  .truth td {
    text-align: right;
    padding: var(--sp-1) var(--sp-2);
    color: var(--text);
    border-bottom: 1px solid var(--grid);
  }
  .truth tbody tr {
    cursor: pointer;
  }
  .truth tbody tr:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .truth tr.is-selected td {
    background: var(--surface-raised);
  }
  .mark {
    color: var(--text-3);
  }
  .mark.is-ok {
    color: var(--text);
  }
</style>
