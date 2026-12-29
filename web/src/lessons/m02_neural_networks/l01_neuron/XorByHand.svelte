<!--
  XorByHand: XOR computed by three hand-wired threshold neurons, and what
  happens when the activation between the two layers is taken away.

  Data: xor_network.json (weights, inputs, expected outputs), written by
  lessons/m02_neural_networks/l01_neuron/export.py. The arithmetic runs live
  in neuron.ts, which is tested against the same file.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Toggle, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { collapse, tinyNetwork, type TinyNetwork } from './neuron';

  const LESSON = 'm02_neural_networks/l01_neuron';

  interface XorFile extends TinyNetwork {
    inputs: number[][];
    /** The XOR of each input pair, computed in Python. */
    with_step: { output: number[] };
  }

  let net = $state<XorFile | null>(null);
  let active = $state(true);
  let row = $state(1);

  onMount(async () => {
    net = await loadData<XorFile>(LESSON, 'xor_network');
  });

  const rows = $derived(
    net ? net.inputs.map((x) => ({ x, ...tinyNetwork(net as XorFile, x, active) })) : [],
  );
  const current = $derived(rows[row]);
  const single = $derived(net ? collapse(net) : null);
  const right = $derived(rows.filter((r, i) => r.output === net?.with_step.output[i]).length);
  const n = (v: number) => fmt(v, Number.isInteger(v) ? 0 : 1);

  // The diagram is laid out in real pixels (the viewBox is the measured width),
  // so its labels keep their size on a phone.
  const box = new ElementSize(480, 210);
  const H = 210;
  const Y = { top: 60, bottom: 150, out: 105 };
  const R = { input: 22, neuron: 24 };
  const g = $derived.by(() => {
    const W = Math.round(Math.min(480, Math.max(280, box.width)));
    const xi = 30;
    const xh = Math.round(W * 0.5);
    const xo = W - 50;
    const from = xi + R.input; // where the first-layer edges start
    const to = xh - R.neuron; // and where they end
    const cross = (from + to) / 2;
    return {
      W,
      xi,
      xh,
      xo,
      from,
      to,
      cross,
      span: to - from,
      mid: (xh + R.neuron + xo - R.neuron) / 2,
    };
  });

  function reset() {
    active = true;
    row = 1;
  }
</script>

<Piece
  id="xor-by-hand"
  title="XOR from three neurons"
  data="real"
  width="text"
  prompt="Switch the hidden activation off and watch the output column."
  source="lessons/m02_neural_networks/l01_neuron/neuron.py"
  onreset={reset}
  grid={false}
>
  {#if net && current}
    <div class="diagram-box" use:box.observe>
      <svg
        class="diagram"
        width={g.W}
        height={H}
        viewBox={`0 0 ${g.W} ${H}`}
        role="img"
        aria-label="Two inputs feed two hidden neurons, an OR and a NAND, which feed an AND neuron."
      >
        <!-- edges -->
        <line class="edge" x1={g.from} y1={Y.top} x2={g.to} y2={Y.top} />
        <line class="edge" x1={g.from} y1={Y.bottom} x2={g.to} y2={Y.top + 4} />
        <line class="edge is-neg" x1={g.from} y1={Y.top} x2={g.to} y2={Y.bottom - 4} />
        <line class="edge is-neg" x1={g.from} y1={Y.bottom} x2={g.to} y2={Y.bottom} />
        <line class="edge" x1={g.xh + R.neuron} y1={Y.top} x2={g.xo - R.neuron} y2={Y.out - 5} />
        <line class="edge" x1={g.xh + R.neuron} y1={Y.bottom} x2={g.xo - R.neuron} y2={Y.out + 5} />

        <text class="w" x={g.cross} y={Y.top - 8} text-anchor="middle">
          ×{n(net.hidden.w[0][0])}
        </text>
        <text class="w" x={g.cross - 0.24 * g.span} y={Y.out + 7} text-anchor="middle">
          ×{n(net.hidden.w[0][1])}
        </text>
        <text class="w" x={g.cross + 0.26 * g.span} y={Y.out + 7} text-anchor="middle">
          ×{n(net.hidden.w[1][0])}
        </text>
        <text class="w" x={g.cross} y={Y.bottom + 18} text-anchor="middle">
          ×{n(net.hidden.w[1][1])}
        </text>
        <text class="w" x={g.mid} y={Y.top + 10} text-anchor="middle">×{n(net.out.w[0])}</text>
        <text class="w" x={g.mid} y={Y.bottom - 4} text-anchor="middle">×{n(net.out.w[1])}</text>

        <!-- inputs -->
        <circle class="node is-input" cx={g.xi} cy={Y.top} r={R.input} />
        <text class="val" x={g.xi} y={Y.top + 5} text-anchor="middle">{current.x[0]}</text>
        <text class="name" x={g.xi} y={Y.top - 34} text-anchor="middle">x1</text>
        <circle class="node is-input" cx={g.xi} cy={Y.bottom} r={R.input} />
        <text class="val" x={g.xi} y={Y.bottom + 5} text-anchor="middle">{current.x[1]}</text>
        <text class="name" x={g.xi} y={Y.bottom + 40} text-anchor="middle">x2</text>

        <!-- hidden -->
        <circle
          class="node is-hidden"
          class:is-linear={!active}
          cx={g.xh}
          cy={Y.top}
          r={R.neuron}
        />
        <text class="val" x={g.xh} y={Y.top + 5} text-anchor="middle">{n(current.hidden[0])}</text>
        <text class="name" x={g.xh} y={Y.top - 36} text-anchor="middle">
          h1: OR, b {n(net.hidden.b[0])}
        </text>
        <circle
          class="node is-hidden"
          class:is-linear={!active}
          cx={g.xh}
          cy={Y.bottom}
          r={R.neuron}
        />
        <text class="val" x={g.xh} y={Y.bottom + 5} text-anchor="middle">
          {n(current.hidden[1])}
        </text>
        <text class="name" x={g.xh} y={Y.bottom + 42} text-anchor="middle">
          h2: NAND, b {n(net.hidden.b[1])}
        </text>

        <!-- output -->
        <circle class="node is-out" cx={g.xo} cy={Y.out} r={R.neuron} />
        <text class="val" x={g.xo} y={Y.out + 5} text-anchor="middle">{current.output}</text>
        <text class="name" x={g.xo} y={Y.out - 37} text-anchor="middle">AND, b {n(net.out.b)}</text>
        <text class="name" x={g.xo} y={Y.out + 43} text-anchor="middle">z = {n(current.z)}</text>
      </svg>
    </div>

    <table>
      <thead>
        <tr>
          <th>x1</th><th>x2</th><th>h1</th><th>h2</th><th>z</th><th>output</th><th>XOR</th><th
            aria-label="right?"
          >
            ok
          </th>
        </tr>
      </thead>
      <tbody>
        {#each rows as r, i (i)}
          {@const ok = r.output === net?.with_step.output[i]}
          <tr
            class:is-selected={i === row}
            tabindex="0"
            aria-label={`Show inputs ${r.x[0]}, ${r.x[1]} on the diagram`}
            onclick={() => (row = i)}
            onkeydown={(e) =>
              (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), (row = i))}
          >
            <td>{r.x[0]}</td>
            <td>{r.x[1]}</td>
            <td>{n(r.hidden[0])}</td>
            <td>{n(r.hidden[1])}</td>
            <td>{n(r.z)}</td>
            <td><b>{r.output}</b></td>
            <td>{net?.with_step.output[i]}</td>
            <td class="mark">{ok ? '✓' : '✗'}</td>
          </tr>
        {/each}
      </tbody>
    </table>

    <p class="note">
      {#if active}
        {right} of 4 right. h1 fires for "at least one input is on", h2 for "not both", and the output
        fires only when both agree.
      {:else if single}
        {right} of 4 right. Without the step, h1 + h2 is {n(rows[0].hidden[0] + rows[0].hidden[1])} for
        every input, so z is always {n(rows[0].z)}. The three neurons have collapsed into one with w
        = [{n(single.w[0])}, {n(single.w[1])}] and b = {n(single.b)}.
      {/if}
    </p>
  {/if}

  {#snippet controls()}
    <Toggle label="Step activation in the hidden layer" bind:checked={active} />
  {/snippet}
</Piece>

<style>
  .diagram-box {
    min-width: 0;
    margin-bottom: var(--sp-3);
  }
  .diagram {
    display: block;
    max-width: 100%;
    margin-inline: auto;
    font-family: var(--font-mono);
  }
  .edge {
    stroke: var(--c-param);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .edge.is-neg {
    stroke-dasharray: 2 6;
  }
  .node {
    fill: var(--surface);
    stroke-width: 2;
  }
  .node.is-input {
    stroke: var(--c-token);
  }
  .node.is-hidden {
    stroke: var(--c-vector);
  }
  .node.is-hidden.is-linear {
    stroke-dasharray: 4 4;
  }
  .node.is-out {
    stroke: var(--c-prob);
  }
  .val {
    font-size: var(--fs-1);
    font-weight: 600;
    fill: var(--text);
  }
  .name {
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .w {
    font-size: var(--fs-00);
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
    stroke-linejoin: round;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  th {
    font-weight: 400;
    color: var(--text-3);
    text-align: right;
    padding: var(--sp-1) var(--sp-2);
    border-bottom: 1px solid var(--line);
  }
  td {
    text-align: right;
    padding: var(--sp-1) var(--sp-2);
    color: var(--text);
    border-bottom: 1px solid var(--grid);
  }
  td b {
    font-weight: 700;
  }
  tbody tr {
    cursor: pointer;
  }
  tbody tr:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  tr.is-selected td {
    background: var(--surface-raised);
  }
  .mark {
    color: var(--text-2);
  }
  .note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
    min-height: 4.5em;
  }
  @media (max-width: 34rem) {
    th,
    td {
      padding-inline: var(--sp-1);
    }
  }
</style>
