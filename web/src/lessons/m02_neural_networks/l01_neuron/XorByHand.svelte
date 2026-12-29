<!--
  XorByHand: XOR computed by three hand-wired threshold neurons, and what
  happens when the activation between the two layers is taken away.

  Data: xor_network.json (weights, inputs, expected outputs), written by
  lessons/m02_neural_networks/l01_neuron/export.py. The arithmetic runs live
  in neuron.ts, which is tested against the same file.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { collapse, tinyNetwork, type TinyNetwork } from './neuron';

  const LESSON = 'm02_neural_networks/l01_neuron';
  const XOR = [0, 1, 1, 0];

  interface XorFile extends TinyNetwork {
    inputs: number[][];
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
  const right = $derived(rows.filter((r, i) => r.output === XOR[i]).length);
  const n = (v: number) => fmt(v, Number.isInteger(v) ? 0 : 1);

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
  prompt="Switch the hidden activation off and watch the last column."
  source="lessons/m02_neural_networks/l01_neuron/neuron.py"
  onreset={reset}
>
  {#if net && current}
    <svg
      class="diagram"
      viewBox="0 0 380 210"
      role="img"
      aria-label="Two inputs feed two hidden neurons, an OR and a NAND, which feed an AND neuron."
    >
      <!-- edges -->
      <line class="edge" x1="52" y1="60" x2="168" y2="60" />
      <line class="edge" x1="52" y1="150" x2="168" y2="64" />
      <line class="edge is-neg" x1="52" y1="60" x2="168" y2="146" />
      <line class="edge is-neg" x1="52" y1="150" x2="168" y2="150" />
      <line class="edge" x1="216" y1="60" x2="306" y2="100" />
      <line class="edge" x1="216" y1="150" x2="306" y2="110" />

      <text class="w" x="110" y="52" text-anchor="middle">×{n(net.hidden.w[0][0])}</text>
      <text class="w" x="82" y="112" text-anchor="middle">×{n(net.hidden.w[0][1])}</text>
      <text class="w" x="140" y="112" text-anchor="middle">×{n(net.hidden.w[1][0])}</text>
      <text class="w" x="110" y="168" text-anchor="middle">×{n(net.hidden.w[1][1])}</text>
      <text class="w" x="262" y="70" text-anchor="middle">×{n(net.out.w[0])}</text>
      <text class="w" x="262" y="146" text-anchor="middle">×{n(net.out.w[1])}</text>

      <!-- inputs -->
      <circle class="node is-input" cx="30" cy="60" r="22" />
      <text class="val" x="30" y="65" text-anchor="middle">{current.x[0]}</text>
      <text class="name" x="30" y="26" text-anchor="middle">x1</text>
      <circle class="node is-input" cx="30" cy="150" r="22" />
      <text class="val" x="30" y="155" text-anchor="middle">{current.x[1]}</text>
      <text class="name" x="30" y="190" text-anchor="middle">x2</text>

      <!-- hidden -->
      <circle class="node is-hidden" class:is-linear={!active} cx="192" cy="60" r="24" />
      <text class="val" x="192" y="65" text-anchor="middle">{n(current.hidden[0])}</text>
      <text class="name" x="192" y="24" text-anchor="middle">h1: OR, b {n(net.hidden.b[0])}</text>
      <circle class="node is-hidden" class:is-linear={!active} cx="192" cy="150" r="24" />
      <text class="val" x="192" y="155" text-anchor="middle">{n(current.hidden[1])}</text>
      <text class="name" x="192" y="192" text-anchor="middle">
        h2: NAND, b {n(net.hidden.b[1])}
      </text>

      <!-- output -->
      <circle class="node is-out" cx="330" cy="105" r="24" />
      <text class="val" x="330" y="110" text-anchor="middle">{current.output}</text>
      <text class="name" x="330" y="68" text-anchor="middle">AND, b {n(net.out.b)}</text>
      <text class="name" x="330" y="148" text-anchor="middle">z = {n(current.z)}</text>
    </svg>

    <table>
      <thead>
        <tr>
          <th>x1</th><th>x2</th><th>h1</th><th>h2</th><th>z</th><th>output</th><th>XOR</th><th></th>
        </tr>
      </thead>
      <tbody>
        {#each rows as r, i (i)}
          {@const ok = r.output === XOR[i]}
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
            <td>{XOR[i]}</td>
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
  .diagram {
    display: block;
    width: 100%;
    max-width: 30rem;
    height: auto;
    margin: 0 auto var(--sp-3);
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
    font-size: 15px;
    font-weight: 600;
    fill: var(--text);
  }
  .name {
    font-size: 12px;
    fill: var(--text-2);
  }
  .w {
    font-size: 12px;
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
    stroke-linejoin: round;
  }

  table {
    width: 100%;
    border-collapse: collapse;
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
</style>
