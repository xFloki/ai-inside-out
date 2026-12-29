<!--
  RopeRotation: RoPE as rotation. One query and one key, each split into pairs of numbers.
  Moving a token to position p turns every one of its pairs by p times that pair's speed.
  The score between the two depends only on the angle between them, so only on the offset.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Toggle, Readout, Legend } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import { LESSON, scoreByOffset, type RopeFile } from './position';

  const START = { m: 9, n: 4 };
  const R = 50;
  const SIZE = 2 * R + 14;

  let file = $state<RopeFile | null>(null);
  let failed = $state('');
  let m = $state(START.m);
  let n = $state(START.n);
  let together = $state(false);

  onMount(() => {
    loadData<RopeFile>(LESSON, 'rope')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const last = $derived(file ? file.n_positions - 1 : 31);
  const pairs = $derived(file ? file.frequencies.length : 0);
  // Scale so that the longest pair of either vector touches the circle.
  const scale = $derived.by(() => {
    if (!file) return 1;
    let longest = 0;
    for (let p = 0; p < pairs; p++) {
      longest = Math.max(
        longest,
        Math.hypot(file.q[2 * p], file.q[2 * p + 1]),
        Math.hypot(file.k[2 * p], file.k[2 * p + 1]),
      );
    }
    return (R - 6) / longest;
  });
  const curve = $derived(file ? scoreByOffset(file.scores) : []);
  const score = $derived(file ? file.scores[m][n] : 0);
  const extent = $derived.by(() => {
    const values = curve.map((c) => c.score);
    return { lo: Math.min(...values, 0), hi: Math.max(...values, 0) };
  });

  function setQuery(value: number) {
    const shift = value - m;
    if (together) {
      // Keep the offset: move the key by the same amount, as far as the table allows.
      const allowed = Math.max(-n, Math.min(last - n, shift));
      n += allowed;
      m += allowed;
    } else {
      m = value;
    }
  }

  function setKey(value: number) {
    const shift = value - n;
    if (together) {
      const allowed = Math.max(-m, Math.min(last - m, shift));
      m += allowed;
      n += allowed;
    } else {
      n = value;
    }
  }

  function reset() {
    m = START.m;
    n = START.n;
    together = false;
  }

  // Chart geometry.
  const W = 560;
  const H = 120;
  const PAD = { l: 34, r: 10, t: 10, b: 22 };
  const cx = (offset: number) => PAD.l + ((offset + last) / (2 * last)) * (W - PAD.l - PAD.r);
  const cy = (value: number) =>
    PAD.t + (1 - (value - extent.lo) / (extent.hi - extent.lo || 1)) * (H - PAD.t - PAD.b);
  const path = $derived(
    curve
      .map((c, i) => `${i ? 'L' : 'M'}${cx(c.offset).toFixed(1)},${cy(c.score).toFixed(1)}`)
      .join(''),
  );
</script>

<Piece
  id="rope-rotation"
  title="RoPE: position as rotation"
  data="illustrative"
  prompt="Switch on “Move both together” and drag a slider: every arrow turns, the score does not. Switch it off and drag again."
  source="lessons/m04_transformer/l03_position/position.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <ul class="planes">
      {#each file.frequencies as frequency, p (p)}
        {@const qx = file.q_rotated[m][2 * p] * scale}
        {@const qy = file.q_rotated[m][2 * p + 1] * scale}
        {@const kx = file.k_rotated[n][2 * p] * scale}
        {@const ky = file.k_rotated[n][2 * p + 1] * scale}
        <li>
          <svg
            width={SIZE}
            height={SIZE}
            viewBox={`${-SIZE / 2} ${-SIZE / 2} ${SIZE} ${SIZE}`}
            aria-hidden="true"
          >
            <circle r={R} fill="none" stroke="var(--line)" />
            <line x1={-R} x2={R} y1="0" y2="0" stroke="var(--grid-strong)" />
            <line y1={-R} y2={R} x1="0" x2="0" stroke="var(--grid-strong)" />
            <line
              x1="0"
              y1="0"
              x2={kx}
              y2={-ky}
              stroke="var(--c-vector)"
              stroke-width="2"
              stroke-dasharray="4 3"
              stroke-linecap="round"
            />
            <line
              x1="0"
              y1="0"
              x2={qx}
              y2={-qy}
              stroke="var(--c-vector)"
              stroke-width="2"
              stroke-linecap="round"
            />
            <circle
              cx={kx}
              cy={-ky}
              r="4"
              fill="var(--surface)"
              stroke="var(--c-vector)"
              stroke-width="2"
            />
            <circle
              cx={qx}
              cy={-qy}
              r="4"
              fill="var(--c-vector)"
              stroke="var(--surface)"
              stroke-width="2"
            />
            <text
              class="tip"
              x={qx * 0.62 - qy * 0.2}
              y={-qy * 0.62 - qx * 0.2 + 4}
              text-anchor="middle"
            >
              q
            </text>
            <text
              class="tip"
              x={kx * 0.62 + ky * 0.2}
              y={-ky * 0.62 + kx * 0.2 + 4}
              text-anchor="middle"
            >
              k
            </text>
          </svg>
          <span class="plane-name">pair {p}</span>
          <span class="plane-speed">turns {fmt(frequency, 2)} rad per position</span>
          <span class="plane-score">adds {fmtSigned(file.pair_scores[m][n][p], 2)}</span>
        </li>
      {/each}
    </ul>

    <figure class="curve">
      <figcaption>
        score for every offset (query position − key position); the dot is where you are
      </figcaption>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Score by offset. Current offset ${m - n}, score ${fmt(score, 2)}.`}
      >
        <line x1={PAD.l} x2={W - PAD.r} y1={cy(0)} y2={cy(0)} stroke="var(--grid-strong)" />
        {#each [-last, -16, 0, 16, last] as tick (tick)}
          <text class="tick" x={cx(tick)} y={H - 6} text-anchor="middle">
            {tick > 0 ? `+${tick}` : tick}
          </text>
        {/each}
        <text class="tick" x={PAD.l - 6} y={cy(extent.hi) + 4} text-anchor="end">
          {fmt(extent.hi, 1)}
        </text>
        <text class="tick" x={PAD.l - 6} y={cy(extent.lo) + 4} text-anchor="end">
          {fmt(extent.lo, 1)}
        </text>
        <path
          d={path}
          fill="none"
          stroke="var(--c-attention)"
          stroke-width="2"
          stroke-linejoin="round"
        />
        <line
          x1={cx(m - n)}
          x2={cx(m - n)}
          y1={PAD.t}
          y2={H - PAD.b}
          stroke="var(--text-3)"
          stroke-dasharray="2 3"
        />
        <circle
          cx={cx(m - n)}
          cy={cy(score)}
          r="5"
          fill="var(--c-attention)"
          stroke="var(--surface)"
          stroke-width="2"
        />
      </svg>
    </figure>
  {/if}

  {#snippet readout()}
    <Readout label="offset" value={fmtSigned(m - n, 0)} hint="query − key" />
    <Readout label="score q · k" value={fmt(score, 2)} kind="attention" large />
    <Legend
      items={[
        { kind: 'vector', label: 'query pair', mark: 'line' },
        { kind: 'vector', label: 'key pair', mark: 'dash' },
        { kind: 'attention', label: 'score', mark: 'line' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Query position"
      value={m}
      min={0}
      max={last}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      oninput={setQuery}
    />
    <Slider
      label="Key position"
      value={n}
      min={0}
      max={last}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      oninput={setKey}
    />
    <Toggle label="Move both together" bind:checked={together} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .planes {
    list-style: none;
    margin: 0 0 var(--sp-4);
    padding: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-4) var(--sp-3);
  }
  .planes li {
    margin: 0;
    display: grid;
    justify-items: center;
    gap: 1px;
    font-size: var(--fs-00);
    text-align: center;
  }
  .planes svg {
    max-width: 100%;
    height: auto;
  }
  .tip {
    font-size: 12px;
    fill: var(--text);
  }
  .plane-name {
    color: var(--text);
  }
  .plane-speed {
    color: var(--text-3);
  }
  .plane-score {
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .curve {
    margin: 0 auto;
    max-width: 48rem;
  }
  .curve figcaption {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .curve svg {
    display: block;
    width: 100%;
    height: auto;
  }
  .tick {
    font-size: 11px;
    fill: var(--text-3);
  }
  @media (max-width: 34rem) {
    .planes {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
</style>
