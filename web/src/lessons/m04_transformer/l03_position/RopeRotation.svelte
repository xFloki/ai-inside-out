<!--
  RopeRotation: RoPE as rotation. One query and one key, each split into pairs of numbers.
  Moving a token to position p turns every one of its pairs by p times that pair's speed.
  The score between the two depends only on the angle between them, so only on the offset.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Toggle, Readout, Legend, LineChart } from '@kit';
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

  function setQuery(value: number) {
    // Together: keep the offset, so the key moves by the same amount.
    if (together) n += value - m;
    m = value;
  }

  function setKey(value: number) {
    if (together) m += value - n;
    n = value;
  }

  function reset() {
    m = START.m;
    n = START.n;
    together = false;
  }

  // With "Move both together" on, each slider stops where the other token would leave the table,
  // so a slider can never show a position that the picture does not.
  const offset = $derived(m - n);
  const queryRange = $derived(
    together
      ? { min: Math.max(0, offset), max: Math.min(last, last + offset) }
      : { min: 0, max: last },
  );
  const keyRange = $derived(
    together
      ? { min: Math.max(0, -offset), max: Math.min(last, last - offset) }
      : { min: 0, max: last },
  );
  const points = $derived(curve.map((c) => [c.offset, c.score] as const));
</script>

<Piece
  id="rope-rotation"
  title="RoPE: position as rotation"
  data="illustrative"
  grid={false}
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

    <p class="made">
      The query and the key are made by hand so that they match best when the key is one position
      behind the query. The speeds use a base of {file.base} instead of the usual 10,000, so that
      {file.d_head} numbers are enough to show fast and slow pairs.
    </p>
    <figure class="curve">
      <figcaption>The score for every offset. The vertical line marks yours.</figcaption>
      <LineChart
        label={`Score by offset. Current offset ${offset}, score ${fmt(score, 2)}.`}
        series={[{ name: 'score', kind: 'attention', points }]}
        xLabel="offset (query position − key position)"
        yLabel="score"
        xDomain={[-last, last]}
        xFormat={(v) => fmtSigned(v, 0)}
        yFormat={(v) => fmtSigned(v, 0)}
        height={170}
        cursor={offset}
        legend="none"
      />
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
      min={queryRange.min}
      max={queryRange.max}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      oninput={setQuery}
    />
    <Slider
      label="Key position"
      value={n}
      min={keyRange.min}
      max={keyRange.max}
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
    font-size: var(--fs-00);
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
  .made {
    margin: 0 auto var(--sp-4);
    max-width: 48rem;
    font-size: var(--fs-00);
    line-height: 1.5;
    font-family: var(--font-body);
    color: var(--text-2);
  }
  @media (max-width: 34rem) {
    .planes {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
</style>
