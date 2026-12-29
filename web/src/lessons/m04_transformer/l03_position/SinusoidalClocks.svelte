<!--
  SinusoidalClocks: the sinusoidal position table, and one row of it read as clock hands.
  Each pair of columns is (sin, cos) of an angle that grows with the position, so each pair
  is a hand that turns at its own speed.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Slider, Legend, Timeline, signMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import HeatCanvas from './HeatCanvas.svelte';
  import { LESSON, period, type SinusoidalFile } from './position';

  const CLOCKS = 8;
  const R = 26;

  let file = $state<SinusoidalFile | null>(null);
  let failed = $state('');
  const tl = new Timeline({ duration: 16 });

  onMount(() => {
    loadData<SinusoidalFile>(LESSON, 'sinusoidal')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const last = $derived(file ? file.n_positions - 1 : 63);
  const position = $derived(Math.round(tl.progress * last));
  const row = $derived(file ? file.encoding[position] : []);

  function goTo(p: number) {
    tl.pause();
    tl.seek((p / last) * tl.duration);
  }

  function turns(frequency: number): string {
    const p = period(frequency);
    return p < 100 ? fmt(p, 1) : fmt(p, 0);
  }
</script>

<Piece
  id="position-clocks"
  title="Position as a set of clock hands"
  data="real"
  prompt="Press play, or drag the position. Watch the first hand race while the last ones barely move."
  source="lessons/m04_transformer/l03_position/position.py"
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !file}
        <p class="status">Loading…</p>
      {:else}
        <div class="layout">
          <figure class="table">
            <figcaption>
              the whole table: {file.n_positions} positions (rows) × {file.d_model} dimensions (columns)
            </figcaption>
            <div class="table-body">
              <span class="axis" aria-hidden="true">
                <span>0</span><span>position</span><span>{last}</span>
              </span>
              <div class="heat">
                <HeatCanvas
                  values={file.encoding}
                  mode="sign"
                  label={`Sinusoidal encoding for ${file.n_positions} positions and ${file.d_model} dimensions. Position ${position} is marked.`}
                  markRow={position}
                  onhover={(cell) => cell && goTo(cell.row)}
                />
              </div>
            </div>
          </figure>

          <div class="detail">
            <p class="detail-title">
              row {position}: the {file.d_model} numbers added to the token at position {position}
            </p>
            <div class="strip" aria-hidden="true">
              {#each row as value, d (d)}
                <span class:is-pair-start={d % 2 === 0} style:background={signMix(value * 0.85)}
                ></span>
              {/each}
            </div>
            <p class="detail-title">
              the first {CLOCKS} pairs of that row, drawn as hands, with the number of positions one turn
              takes
            </p>
            <ul class="clocks">
              {#each file.frequencies.slice(0, CLOCKS) as frequency, pair (pair)}
                {@const sin = row[2 * pair]}
                {@const cos = row[2 * pair + 1]}
                <li>
                  <svg
                    width={2 * R + 8}
                    height={2 * R + 8}
                    viewBox={`${-R - 4} ${-R - 4} ${2 * R + 8} ${2 * R + 8}`}
                    aria-hidden="true"
                  >
                    <circle r={R} fill="none" stroke="var(--line)" />
                    <line x1="0" y1={-R} x2="0" y2={-R + 5} stroke="var(--text-3)" />
                    <line
                      x1="0"
                      y1="0"
                      x2={sin * R}
                      y2={-cos * R}
                      stroke="var(--c-vector)"
                      stroke-width="2"
                      stroke-linecap="round"
                    />
                    <circle
                      cx={sin * R}
                      cy={-cos * R}
                      r="3.5"
                      fill="var(--c-vector)"
                      stroke="var(--surface)"
                      stroke-width="2"
                    />
                  </svg>
                  <span class="clock-name">pair {pair}</span>
                  <span class="clock-values">sin {fmt(sin, 2)}<br />cos {fmt(cos, 2)}</span>
                  <span class="clock-period">1 turn:<br />{turns(frequency)} pos.</span>
                </li>
              {/each}
            </ul>
          </div>
        </div>
      {/if}
    {/snippet}
    {#snippet caption()}
      <p class="note">
        Each hand shows two numbers of the row: how far it reaches sideways (a sine) and upward (a
        cosine). No two positions set all the hands the same way, which is what makes the row a
        usable address.
      </p>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Legend
      items={[
        { kind: 'neg', label: 'negative' },
        { kind: 'pos', label: 'positive' },
        { kind: 'vector', label: 'a pair (sin, cos)', mark: 'line' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Position"
      value={position}
      min={0}
      max={last}
      step={1}
      format={(v) => String(v)}
      kind="vector"
      width="16rem"
      oninput={goTo}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5) var(--sp-6);
    align-items: flex-start;
  }
  figure {
    margin: 0;
  }
  figcaption,
  .detail-title {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .table {
    flex: 0 1 17rem;
    min-width: 0;
  }
  .table-body {
    display: flex;
    gap: var(--sp-3);
  }
  .axis {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: flex-end;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .axis span:nth-child(2) {
    writing-mode: vertical-rl;
    transform: rotate(180deg);
  }
  .heat {
    flex: 1 1 auto;
    aspect-ratio: 32 / 44;
    min-width: 0;
    cursor: crosshair;
  }
  .detail {
    flex: 1 1 19rem;
    min-width: 0;
  }
  .strip {
    display: flex;
    gap: 1px;
    margin-bottom: var(--sp-4);
  }
  .strip span {
    flex: 1 1 0;
    height: 1.1rem;
    border-radius: 1px;
    /* An outline, so that a value near 0 is still a visible cell. */
    box-shadow: inset 0 0 0 1px var(--line);
  }
  .strip .is-pair-start {
    margin-left: 2px;
  }
  .clocks {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(4.4rem, 1fr));
    gap: var(--sp-4) var(--sp-2);
  }
  .clocks li {
    margin: 0;
    display: grid;
    justify-items: center;
    gap: 1px;
    font-size: var(--fs-00);
    text-align: center;
  }
  .clock-name {
    color: var(--text);
  }
  .clock-values {
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .clock-period {
    color: var(--text-3);
  }
  .note {
    margin: 0;
  }
</style>
