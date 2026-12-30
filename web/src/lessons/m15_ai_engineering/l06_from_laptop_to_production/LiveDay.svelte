<!--
  240 messages in the order they came. After message 120 a smaller model answers at the same
  address. Choose what the dashboard watches, set the alarm, and see when it rings.
  Data: web/public/data/m15_ai_engineering/l06_from_laptop_to_production/live.json
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    firstAlarm,
    median,
    recentShare,
    swapAfter,
    type Live,
    type Note,
  } from './production';

  type Signal = 'errors' | 'speed' | 'person' | 'truth';
  const SIGNALS: { value: Signal; label: string }[] = [
    { value: 'errors', label: 'Errors' },
    { value: 'speed', label: 'Reply time' },
    { value: 'person', label: 'Sent to a person' },
    { value: 'truth', label: 'Wrong answers' },
  ];
  const MARKS = { errors: 'no reply', person: 'sent to a person', truth: 'not right', speed: '' };
  const START = { signal: 'errors' as Signal, window: 20, limit: 20, at: 138 };
  const W = 720;
  const H = 150;
  const TOP = 2200; // ms

  let data = $state<Live | null>(null);
  let signal = $state<Signal>(START.signal);
  let window = $state(START.window);
  let limit = $state(START.limit);
  let at = $state(START.at);

  onMount(async () => {
    data = await loadData<Live>(LESSON, 'live');
  });

  const notes = $derived<Note[]>(data?.notes ?? []);
  const swap = $derived(notes.length ? swapAfter(notes) : 0);
  const unit = $derived(notes.length ? W / notes.length : 0);
  const isBad = (note: Note): boolean =>
    signal === 'errors'
      ? note.problem === 'no reply'
      : signal === 'person'
        ? note.problem !== null
        : signal === 'truth'
          ? !note.right
          : false;
  const bad = $derived(notes.map(isBad));
  const shares = $derived(recentShare(bad, window));
  const alarm = $derived(signal === 'speed' ? null : firstAlarm(bad, window, limit / 100));
  const line = $derived(
    shares
      .map((share, i) => (share === null ? '' : `${(i + 0.5) * unit},${H - share * H}`))
      .filter(Boolean)
      .join(' '),
  );
  const half = (from: number, to?: number) => notes.slice(from, to);
  const says = $derived.by(() => {
    if (!data) return '';
    const [first, second] = [half(0, swap), half(swap)];
    const count = (list: Note[]) => list.filter(isBad).length;
    if (signal === 'speed') {
      const ms = [first, second].map((list) => Math.round(median(list.map((n) => n.ms))));
      return `The typical reply took ${ms[0]} ms with the first model and ${ms[1]} ms with the second. Good news, unless somebody asks why it changed.`;
    }
    if (signal === 'errors') return 'Every request came back with status 200. Nothing to see.';
    const early =
      alarm && alarm <= swap
        ? ` The alarm rings at ${alarm}, before the swap: the first model makes mistakes too.`
        : '';
    const pair = `${count(first)} of the first ${first.length} and ${count(second)} of the last ${second.length}`;
    return signal === 'person'
      ? `The check in the service sent ${pair} to a person.`
      : `${pair} were wrong or went to a person for nothing. We can count this because we wrote the messages. A live service cannot.${early}`;
  });
  const picked = $derived(notes[at - 1] ?? null);
  /** Wrong answers that reached a queue between the swap and the alarm. */
  const slipped = $derived(
    half(swap, alarm ?? undefined).filter((note) => !note.right && note.problem === null).length,
  );
</script>

<Piece
  id="live-day"
  title="Something changed after message 120"
  data="real"
  prompt="Go through the four signals. Which ones notice that another model took over?"
  source="lessons/m15_ai_engineering/l06_from_laptop_to_production/monitor.py"
  grid={false}
  onreset={() => ({ signal, window, limit, at } = START)}
>
  <div class="day" class:is-truth={signal === 'truth'}>
    <div class="axis" aria-hidden="true">
      <span>first model</span><span>smaller model</span>
    </div>
    <div class="plot">
      <svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label={says}>
        <line class="swap" x1={swap * unit} x2={swap * unit} y1="0" y2={H} />
        {#if signal === 'speed'}
          {#each notes as note, i (i)}
            {@const h = (note.ms / TOP) * H}
            <rect class="ms" x={i * unit + 0.5} y={H - h} width={unit - 1} height={h} />
          {/each}
        {:else}
          <polyline class="share" points={line} />
          <line class="limit" x1="0" x2={W} y1={H - (limit / 100) * H} y2={H - (limit / 100) * H} />
          {#if alarm}
            <line class="alarm" x1={alarm * unit} x2={alarm * unit} y1="0" y2={H} />
          {/if}
        {/if}
      </svg>
      <span class="top">{signal === 'speed' ? '2.2 s' : '100%'}</span>
      {#if signal !== 'speed'}
        <span class="mark" style="bottom: {limit}%">alarm above {limit}%</span>
      {/if}
      {#if alarm}
        <span class="bell" style="left: {(alarm / notes.length) * 100}%">rings</span>
      {/if}
    </div>
    <svg class="ticks" viewBox="0 0 {W} 26" preserveAspectRatio="none" aria-hidden="true">
      {#each bad as isMarked, i (i)}
        <rect
          class={isMarked ? 'bad' : 'fine'}
          x={i * unit + 0.4}
          y={isMarked ? 0 : 8}
          width={unit - 0.8}
          height={isMarked ? 26 : 10}
        />
      {/each}
    </svg>
    <div class="pointer" aria-hidden="true"><i style="left: {((at - 0.5) / 240) * 100}%"></i></div>
    {#if signal !== 'speed'}
      <p class="key">
        line: share of the last {window} · tall marks: {MARKS[signal]}
      </p>
    {/if}
    <p class="says" aria-live="polite">{says}</p>

    {#if picked}
      <dl class="note">
        <dt>message {at}</dt>
        <dd class="msg">{picked.message}</dd>
        <dt>model</dt>
        <dd>{picked.model}, {picked.ms} ms</dd>
        <dt>answer</dt>
        <dd>{picked.answer}</dd>
        <dt>the check</dt>
        <dd>{picked.problem ? `${picked.problem}: to a person` : `fine: to ${picked.queue}`}</dd>
        <dt>in truth</dt>
        <dd>
          {picked.right ? 'right' : picked.problem ? 'not solved' : 'wrong, and nobody knows'}
        </dd>
      </dl>
    {/if}
  </div>

  {#snippet readout()}
    <Readout label="alarm at message" value={alarm ? String(alarm) : 'never'} large />
    <Readout
      label="wrong answers between swap and alarm"
      value={alarm && alarm <= swap ? 'too early' : String(slipped)}
      kind="grad"
      large
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Watch" options={SIGNALS} bind:value={signal} />
    <Slider
      label="Look at the last"
      bind:value={window}
      min={5}
      max={40}
      step={5}
      format={(v) => `${v} messages`}
      disabled={signal === 'speed'}
    />
    <Slider
      label="Alarm above"
      bind:value={limit}
      min={0}
      max={60}
      step={5}
      format={(v) => `${v}%`}
      disabled={signal === 'speed'}
    />
    <Slider
      label="Read message"
      bind:value={at}
      min={1}
      max={240}
      step={1}
      format={(v) => String(v)}
    />
  {/snippet}
</Piece>

<style>
  .day {
    --mark: var(--c-tool);
    display: grid;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .axis {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }
  .axis span:last-child {
    padding-left: var(--sp-2);
    color: var(--text);
  }
  .plot {
    position: relative;
    height: 11rem;
    border-block: 1px solid var(--line);
  }
  svg {
    display: block;
    width: 100%;
    height: 100%;
  }
  .plot line,
  .plot polyline {
    fill: none;
    vector-effect: non-scaling-stroke;
  }
  .swap {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 3 4;
  }
  .is-truth {
    --mark: var(--c-grad);
  }
  .key {
    margin: 0;
    font-size: var(--fs-00);
  }
  .share {
    stroke: var(--mark);
    stroke-width: 2.5;
  }
  .limit {
    stroke: var(--text-2);
    stroke-width: 1;
  }
  .alarm {
    stroke: var(--text);
    stroke-width: 2;
  }
  .ms {
    fill: var(--text-3);
  }
  .plot span {
    position: absolute;
    font-size: var(--fs-00);
    line-height: 1.2;
    white-space: nowrap;
    background: var(--surface);
  }
  .top {
    top: 0.25rem;
    left: 0;
  }
  .mark {
    left: 0;
    padding-bottom: 0.2rem;
  }
  .bell {
    top: 0.25rem;
    padding-left: 0.4rem;
    color: var(--text);
  }
  .ticks {
    height: 1.5rem;
  }
  .fine {
    fill: color-mix(in oklab, var(--text-3) 55%, var(--surface));
  }
  .bad {
    fill: var(--mark);
  }
  .pointer {
    position: relative;
    height: 0.6rem;
  }
  .pointer i {
    position: absolute;
    top: 0;
    border: 0.35rem solid transparent;
    border-bottom-color: var(--text);
    border-top: 0;
    transform: translateX(-50%);
  }
  .says {
    min-height: 3em;
    margin: 0;
    max-width: none;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
  }
  .note {
    display: grid;
    grid-template-columns: 7rem minmax(0, 1fr);
    align-content: start;
    gap: 0.3rem var(--sp-3);
    min-height: 9.5rem;
    margin: 0;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
    font-size: var(--fs-00);
    line-height: 1.5;
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .msg {
    font-family: var(--font-body);
    font-size: var(--fs-0);
  }
  @media (max-width: 760px) {
    .says {
      min-height: 6em;
    }
    .note {
      grid-template-columns: 5.6rem minmax(0, 1fr);
      min-height: 11rem;
    }
  }
</style>
