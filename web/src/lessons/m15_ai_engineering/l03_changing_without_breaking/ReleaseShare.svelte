<!--
  Send a share of the traffic to a new version that fails now and then. How long until
  you see the first failure, and how many people got a bad answer by the time you are back on the old
  version? Arithmetic of release.py; the traffic and the reaction time are made up.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON } from './versions';
  import { release, type ReleaseTable } from './release';

  const START_SHARE = 0.5;
  const START_RATE = 0.08;

  let table = $state<ReleaseTable | null>(null);
  let share = $state(START_SHARE);
  let rate = $state(START_RATE);

  onMount(async () => {
    table = await loadData<ReleaseTable>(LESSON, 'release');
  });

  const perHour = $derived(table?.per_hour ?? 200);
  const reaction = $derived(table?.reaction_hours ?? 1);
  const now = $derived(release(share, rate, perHour, reaction));
  const full = $derived(release(1, rate, perHour, reaction));
  const scale = $derived(full.badBefore + full.badWhileReacting);
  const pct = (p: number) => fmtPct(p, p < 0.095 && p * 100 !== Math.round(p * 100) ? 1 : 0);
  const time = (h: number) =>
    h < 1 ? `${Math.round(h * 60)} min` : h < 48 ? `${fmt(h, 1)} h` : `${fmt(h / 24, 1)} days`;

  const rows = $derived([
    { name: 'to everyone', r: full },
    { name: `to ${pct(share)}`, r: now },
  ]);

  function reset() {
    share = START_SHARE;
    rate = START_RATE;
  }
</script>

<Piece
  id="release-share"
  title="A new version, for some of the messages"
  data="illustrative"
  prompt="Drag the share down to 5%. What gets better, and what gets worse?"
  source="lessons/m15_ai_engineering/l03_changing_without_breaking/release.py"
  grid={false}
  onreset={reset}
>
  <h4>
    bad answers sent, on average <span>
      {fmt(share * perHour, 0)} of {perHour} messages an hour
    </span>
  </h4>
  <div class="rows" role="img" aria-label="Bad answers before the old version is back">
    {#each rows as row (row === rows[0] ? 'full' : 'share')}
      <div class="row">
        <span class="name">{row.name}</span>
        <div class="bar">
          <i class="seen" style:width="{(100 * row.r.badBefore) / scale}%"></i>
          <i class="late" style:width="{(100 * row.r.badWhileReacting) / scale}%"></i>
        </div>
        <span class="num">{fmt(row.r.badBefore + row.r.badWhileReacting, 1)}</span>
      </div>
    {/each}
  </div>
  <ul class="key">
    <li><i class="seen"></i>the first one, which you notice</li>
    <li><i class="late"></i>in the hour it takes to switch back</li>
  </ul>

  {#snippet readout()}
    <Readout label="first failure, on average" value={time(now.hoursToFirst)} large />
    <Readout
      label="95% sure to have seen one"
      hint="{now.needed} messages"
      value={time(now.hoursToBeSure)}
      large
    />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Share of the messages"
      bind:value={share}
      min={0.01}
      max={1}
      step={0.01}
      format={pct}
      kind="token"
      width="15rem"
    />
    <Slider
      label="How often it fails"
      bind:value={rate}
      min={0.01}
      max={0.2}
      step={0.01}
      format={pct}
      kind="grad"
      width="15rem"
    />
  {/snippet}
</Piece>

<style>
  h4 {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0 var(--sp-4);
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 500;
    letter-spacing: 0;
    color: var(--text);
  }
  h4 span {
    color: var(--text-3);
    font-weight: 400;
  }
  .rows {
    display: grid;
    gap: var(--sp-3);
    padding-block: var(--sp-3);
  }
  .row {
    display: grid;
    grid-template-columns: 6.5rem minmax(0, 1fr) 3rem;
    gap: var(--sp-3);
    align-items: center;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .num {
    text-align: right;
    color: var(--text);
  }
  .bar {
    display: flex;
    gap: 2px;
    height: 1.8rem;
  }
  .seen {
    background: var(--c-grad);
  }
  .late {
    background: color-mix(in oklab, var(--c-grad) 62%, var(--surface));
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: 0.2rem var(--sp-5);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
  }
  .key i {
    width: 0.8rem;
    height: 0.8rem;
    border-radius: 3px;
  }
</style>
