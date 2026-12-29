<!--
  BlockAnatomy: the wiring of one pre-norm transformer block and where its parameters live.
  The counts come from the same formula as `parameter_breakdown` in transformer_block.py
  (stream.test.ts checks the two agree at the width of GPT-2 small).
-->
<script lang="ts">
  import { Piece, Slider, Segmented, Readout } from '@kit';
  import { fmt } from '@core/format';
  import { blockParameters } from './stream';

  type Part = 'stream' | 'norm' | 'attention' | 'mlp' | 'add';

  const PARTS: { value: Part; label: string }[] = [
    { value: 'stream', label: 'Stream' },
    { value: 'norm', label: 'Norm' },
    { value: 'attention', label: 'Attention' },
    { value: 'mlp', label: 'MLP' },
    { value: 'add', label: 'Add' },
  ];

  let part = $state<Part>('stream');
  let dModel = $state(768);

  const count = $derived(blockParameters(dModel));
  const share = (n: number) => (n / count.total) * 100;
  const millions = (n: number) => (n >= 1e6 ? `${fmt(n / 1e6, 2)} M` : n.toLocaleString('en-US'));

  const about = $derived.by(
    (): { title: string; text: string; formula: string; params: string } => {
      switch (part) {
        case 'stream':
          return {
            title: 'The residual stream',
            text: 'One vector per token, running straight through the block. Nothing ever replaces it: each sublayer reads a copy, computes something, and adds its result back.',
            formula: `shape (T, ${dModel})`,
            params: 'no parameters',
          };
        case 'norm':
          return {
            title: 'Layer normalization',
            text: 'Rescales each token’s vector to mean 0 and variance 1, then applies a learned gain and bias. It acts on the copy a sublayer reads, not on the stream itself. That placement is called pre-norm.',
            formula: 'gain · (x − mean) / std + bias',
            params: `${(2 * dModel).toLocaleString('en-US')} each, ${count.layer_norms.toLocaleString('en-US')} for the two`,
          };
        case 'attention':
          return {
            title: 'Self-attention',
            text: 'The only place where tokens exchange information. Every token collects a weighted blend of what the other tokens offer, as you built in the previous lessons.',
            formula: 'softmax(Q Kᵀ / √d_k) V, then a projection',
            params: `${millions(count.attention)} (4 · d² + 4 · d)`,
          };
        case 'mlp':
          return {
            title: 'The MLP',
            text: `Works on each token alone, with no view of its neighbors: widen to ${4 * dModel} numbers, apply GELU, project back to ${dModel}. Two thirds of the block’s parameters live here.`,
            formula: `${dModel} → ${4 * dModel} → GELU → ${dModel}`,
            params: `${millions(count.mlp)} (8 · d² + 5 · d)`,
          };
        default:
          return {
            title: 'Add',
            text: 'The sublayer’s output is added to the stream. Because of these additions there is a straight path from the first block to the last, which keeps gradients alive and lets any block read what an earlier one wrote.',
            formula: 'x = x + sublayer(norm(x))',
            params: 'no parameters',
          };
      }
    },
  );

  const on = (p: Part) => part === p;
</script>

<Piece
  id="block-anatomy"
  title="Inside one block"
  data="real"
  prompt="Select each part in turn, from Stream to Add. Then drag the width from 768 to 1536: by how much does one block grow?"
  source="lessons/m04_transformer/l04_transformer_block/transformer_block.py"
  onreset={() => {
    part = 'stream';
    dModel = 768;
  }}
>
  <div class="layout">
    <svg
      class="diagram"
      viewBox="0 0 300 392"
      role="img"
      aria-label="Wiring of a pre-norm transformer block: the stream goes straight down; a copy passes through LayerNorm and attention and is added back; then a copy passes through LayerNorm and the MLP and is added back."
    >
      <!-- the stream -->
      <line class="stream" class:is-on={on('stream')} x1="56" y1="14" x2="56" y2="378" />
      <path
        class="arrowhead stream-head"
        class:is-on={on('stream')}
        d="M48,370 L56,384 L64,370 Z"
      />
      <text class="io" x="70" y="22">x in</text>
      <text class="io" x="70" y="384">x out</text>

      {#each [{ y: 44, kind: 'attention' as const, name: 'Attention' }, { y: 212, kind: 'mlp' as const, name: 'MLP' }] as branch (branch.kind)}
        <!-- tap, LayerNorm, sublayer, and the way back -->
        <path class="wire" d={`M56,${branch.y} H176 V${branch.y + 14}`} />
        <path class="wire" d={`M176,${branch.y + 46} V${branch.y + 62}`} />
        <path class="wire" d={`M176,${branch.y + 104} V${branch.y + 124} H70`} />
        <path
          class="arrowhead"
          d={`M76,${branch.y + 119} L66,${branch.y + 124} L76,${branch.y + 129} Z`}
        />
        <circle class="tap" cx="56" cy={branch.y} r="3.5" />

        <g
          class="box norm"
          class:is-on={on('norm')}
          role="presentation"
          onclick={() => (part = 'norm')}
        >
          <rect x="116" y={branch.y + 14} width="120" height="32" rx="4" />
          <text x="176" y={branch.y + 34} text-anchor="middle">LayerNorm</text>
        </g>
        <g
          class={`box ${branch.kind}`}
          class:is-on={on(branch.kind)}
          role="presentation"
          onclick={() => (part = branch.kind)}
        >
          <rect x="116" y={branch.y + 62} width="120" height="42" rx="4" />
          <text x="176" y={branch.y + 87} text-anchor="middle">{branch.name}</text>
        </g>
        <g
          class="box add"
          class:is-on={on('add')}
          role="presentation"
          onclick={() => (part = 'add')}
        >
          <circle cx="56" cy={branch.y + 124} r="11" />
          <path d={`M50,${branch.y + 124} H62 M56,${branch.y + 118} V${branch.y + 130}`} />
        </g>
      {/each}
      <rect
        class="hit"
        x="36"
        y="0"
        width="40"
        height="392"
        role="presentation"
        onclick={() => (part = 'stream')}
      />
      {#each [168, 336] as y (y)}
        <rect
          class="hit"
          x="42"
          y={y - 14}
          width="28"
          height="28"
          role="presentation"
          onclick={() => (part = 'add')}
        />
      {/each}
    </svg>

    <div class="side">
      <div class="about" aria-live="polite">
        <h4>{about.title}</h4>
        <p>{about.text}</p>
        <dl>
          <dt>computes</dt>
          <dd>{about.formula}</dd>
          <dt>parameters</dt>
          <dd>{about.params}</dd>
        </dl>
      </div>

      <figure class="budget">
        <figcaption>where the {millions(count.total)} parameters of one block live</figcaption>
        <div
          class="bar"
          role="img"
          aria-label={`Attention ${fmt(share(count.attention), 1)}%, MLP ${fmt(share(count.mlp), 1)}%, LayerNorms ${fmt(share(count.layer_norms), 2)}%`}
        >
          <span
            class="seg attention"
            class:is-on={on('attention')}
            style:width={`${share(count.attention)}%`}
          ></span>
          <span class="seg mlp" class:is-on={on('mlp')} style:width={`${share(count.mlp)}%`}></span>
          <span
            class="seg norm"
            class:is-on={on('norm')}
            style:width={`${Math.max(0.4, share(count.layer_norms))}%`}
          ></span>
        </div>
        <ul>
          <li><span class="key attention"></span>attention {fmt(share(count.attention), 1)}%</li>
          <li><span class="key mlp"></span>MLP {fmt(share(count.mlp), 1)}%</li>
          <li><span class="key norm"></span>LayerNorms {fmt(share(count.layer_norms), 2)}%</li>
        </ul>
      </figure>
    </div>
  </div>

  {#snippet readout()}
    <Readout
      label="width d_model"
      value={String(dModel)}
      hint={dModel === 768 ? 'GPT-2 small' : undefined}
    />
    <Readout label="attention" value={millions(count.attention)} kind="attention" />
    <Readout label="MLP" value={millions(count.mlp)} kind="param" />
    <Readout label="one block" value={millions(count.total)} />
    <Readout label="12 blocks" value={millions(12 * count.total)} />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Part" value={part} options={PARTS} onchange={(v) => (part = v)} />
    <Slider
      label="Width d_model"
      value={dModel}
      min={64}
      max={2048}
      step={64}
      format={(v) => String(v)}
      width="14rem"
      oninput={(v) => (dModel = v)}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 19rem) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .diagram {
    display: block;
    width: 100%;
    max-width: 19rem;
    height: auto;
    margin-inline: auto;
  }
  .stream {
    stroke: var(--c-vector);
    stroke-width: 6;
    stroke-linecap: round;
    opacity: 0.55;
  }
  .stream.is-on {
    opacity: 1;
  }
  .stream-head {
    fill: var(--c-vector);
    stroke: none;
    opacity: 0.55;
  }
  .stream-head.is-on {
    opacity: 1;
  }
  .io {
    font-size: 12px;
    font-family: var(--font-mono);
    fill: var(--text-3);
  }
  .wire {
    fill: none;
    stroke: var(--text-3);
    stroke-width: 1.5;
  }
  .arrowhead {
    fill: var(--text-3);
  }
  .tap {
    fill: var(--surface);
    stroke: var(--c-vector);
    stroke-width: 2;
  }
  .box {
    cursor: pointer;
  }
  .box rect,
  .box circle {
    fill: var(--surface-raised);
    stroke: var(--line);
    stroke-width: 1.5;
  }
  .box text {
    font-size: 13px;
    font-family: var(--font-mono);
    fill: var(--text);
  }
  .box.add path {
    stroke: var(--text);
    stroke-width: 1.5;
  }
  .box.attention rect {
    fill: color-mix(in oklab, var(--c-attention) 16%, var(--surface));
    stroke: color-mix(in oklab, var(--c-attention) 55%, var(--surface));
  }
  .box.mlp rect {
    fill: color-mix(in oklab, var(--c-param) 16%, var(--surface));
    stroke: color-mix(in oklab, var(--c-param) 55%, var(--surface));
  }
  .box.is-on rect,
  .box.is-on circle {
    stroke: var(--text);
    stroke-width: 2;
  }
  .box.attention.is-on rect {
    fill: color-mix(in oklab, var(--c-attention) 38%, var(--surface));
  }
  .box.mlp.is-on rect {
    fill: color-mix(in oklab, var(--c-param) 38%, var(--surface));
  }
  .hit {
    fill: transparent;
    cursor: pointer;
  }
  .side {
    display: grid;
    gap: var(--sp-5);
  }
  .about h4 {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-1);
  }
  .about p {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    max-width: 34rem;
    line-height: 1.55;
    color: var(--text-2);
    min-height: 4.7em;
  }
  .about dl {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: var(--sp-1) var(--sp-3);
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .about dt {
    color: var(--text-3);
  }
  .about dd {
    margin: 0;
    color: var(--text);
  }
  .budget {
    margin: 0;
    max-width: 34rem;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .budget figcaption {
    margin-bottom: var(--sp-2);
    color: var(--text-3);
  }
  .bar {
    display: flex;
    gap: 2px;
    height: 1.1rem;
  }
  .seg {
    border-radius: 2px;
    opacity: 0.6;
  }
  .seg.is-on {
    opacity: 1;
  }
  .seg.attention,
  .key.attention {
    background: var(--c-attention);
  }
  .seg.mlp,
  .key.mlp {
    background: var(--c-param);
  }
  .seg.norm,
  .key.norm {
    background: var(--text-3);
  }
  .budget ul {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-2) 0 0;
    padding: 0;
    list-style: none;
    color: var(--text-2);
  }
  .budget li {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    margin: 0;
  }
  .key {
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 2px;
  }
  @media (max-width: 44rem) {
    .layout {
      grid-template-columns: 1fr;
    }
    .diagram {
      max-width: 16rem;
    }
    .about p {
      min-height: 0;
    }
  }
</style>
