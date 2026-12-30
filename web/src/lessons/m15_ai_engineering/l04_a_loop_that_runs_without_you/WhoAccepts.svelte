<!--
  What a night is worth with and without a person who reads each repair. The counts of right and
  wrong repairs are the measured ones; the minutes are the learner's own guess.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, saved, type Night } from './night';

  const START = { byHand: 15, review: 3, mistake: 60 };
  const CHECKS = [
    { name: 'yesterday', label: 'price within 30%' },
    { name: 'yesterday-strict', label: 'price within 2%' },
  ];
  const minutes = (v: number) => `${v} min`;

  let m = $state({ ...START });
  let night = $state<Night | null>(null);

  onMount(async () => {
    night = await loadData<Night>(LESSON, 'night');
  });

  const rows = $derived(
    CHECKS.flatMap((check) => {
      const result = night?.totals[`fields+others+${check.name}`]['3b'];
      if (!result) return [];
      return [true, false].map((reviewed) => ({
        id: `${check.name}-${reviewed}`,
        check: check.label,
        who: reviewed ? 'a person accepts' : 'goes in by itself',
        result,
        value: saved(result, m, reviewed),
      }));
    }),
  );
  const best = $derived(Math.max(...rows.map((r) => r.value)));
  const low = $derived(Math.min(0, ...rows.map((r) => r.value)));
  const span = $derived(Math.max(60, best) - low);
  const zero = $derived((-low / span) * 100);
</script>

<Piece
  id="who-accepts"
  title="Who accepts the repair?"
  data="illustrative"
  prompt="Set reading one repair to 1 minute, then to 5. Then make a mistake cost nothing. Which way wins each time?"
  source="lessons/m15_ai_engineering/l04_a_loop_that_runs_without_you/play.py"
  grid={false}
  onreset={() => (m = { ...START })}
>
  <h4>minutes saved in one night <span>against doing all 18 repairs by hand</span></h4>
  <div class="rows" aria-live="polite">
    {#each rows as row (row.id)}
      <div class="row" class:is-best={row.value === best}>
        <span class="who">
          {row.who}
          <small>{row.check}: {row.result.right} right, {row.result.wrong} wrong</small>
        </span>
        <span class="bar" style:--zero={`${zero}%`}>
          <i
            class:is-loss={row.value < 0}
            style:left={`${zero + (Math.min(0, row.value) / span) * 100}%`}
            style:width={`${(Math.abs(row.value) / span) * 100}%`}
          ></i>
        </span>
        <b>{row.value < 0 ? '−' : ''}{Math.abs(row.value)}</b>
      </div>
    {/each}
  </div>

  {#snippet controls()}
    <Slider
      label="A repair by hand"
      min={2}
      max={30}
      step={1}
      bind:value={m.byHand}
      format={minutes}
    />
    <Slider
      label="Reading one repair"
      min={1}
      max={15}
      step={1}
      bind:value={m.review}
      format={minutes}
    />
    <Slider
      label="A mistake nobody sees"
      min={0}
      max={240}
      step={10}
      bind:value={m.mistake}
      format={minutes}
    />
  {/snippet}
</Piece>

<style>
  h4 {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 500;
    letter-spacing: 0;
    color: var(--text);
  }
  h4 span {
    margin-top: 0.25rem;
    display: block;
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-2);
  }
  .rows {
    display: grid;
    gap: var(--sp-3);
  }
  .row {
    display: grid;
    grid-template-columns: 20rem minmax(0, 1fr) 3.5rem;
    gap: var(--sp-3);
    align-items: center;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  small {
    display: block;
    font-size: var(--fs-00);
  }
  .bar {
    position: relative;
    height: 1.4rem;
    border-radius: 3px;
    background: linear-gradient(
      to right,
      transparent calc(var(--zero) - 1px),
      var(--line) calc(var(--zero) - 1px) calc(var(--zero) + 1px),
      transparent calc(var(--zero) + 1px)
    );
  }
  .bar i {
    position: absolute;
    top: 0;
    bottom: 0;
    border-radius: 3px;
    background: color-mix(in oklab, var(--c-prob) 45%, var(--surface));
  }
  .is-best .bar i {
    background: var(--c-prob);
  }
  .bar i.is-loss {
    background: var(--c-grad);
  }
  b {
    text-align: right;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .is-best .who {
    color: var(--text);
  }
  @media (max-width: 760px) {
    .row {
      grid-template-columns: minmax(0, 1fr) 3.5rem;
    }
    .who {
      grid-column: 1 / -1;
    }
  }
</style>
