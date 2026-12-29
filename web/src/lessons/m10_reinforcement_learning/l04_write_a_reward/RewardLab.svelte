<!--
  The learner writes a reward in one line of Python, and a small language model is trained on it
  with GRPO, here in the browser: 200 updates of 64 replies, from the exported start (start.json).
  The run is computed first and then replayed as a function of the timeline.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Button,
    Goal,
    LineChart,
    Piece,
    Readout,
    Scene,
    Segmented,
    Timeline,
    prefersReducedMotion,
    type LineSeries,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    STEPS,
    policyOf,
    smithyOf,
    train,
    type Reward,
    type Start,
    type Step,
  } from './blacksmith';
  import { CodeError, compileReward } from './reward-code';

  const LESSON = 'm10_reinforcement_learning/l04_write_a_reward';
  const PRESETS = [
    { value: 'offer', label: 'right offer' },
    { value: 'gold', label: 'says gold' },
    { value: 'long', label: 'long reply' },
  ] as const;
  const CODE: Record<string, string> = {
    offer: '(customer in words) + (PRICES[customer] in words)',
    gold: 'words.count("gold")',
    long: 'len(words)',
  };
  const LEASHES = [
    { value: 0, label: 'none' },
    { value: 0.04, label: '0.04' },
    { value: 0.3, label: '0.3' },
    { value: 1, label: '1' },
  ] as const;

  let start = $state.raw<Start | null>(null);
  let code = $state(CODE.offer);
  let leash = $state<number>(0);
  /** One entry per update. Only the first one while the line has not been trained yet. */
  let log = $state.raw<Step[]>([]);
  let training = $state(false);
  let failure = $state('');
  let runId = 0;
  let innerWidth = $state(1280);
  const phone = $derived(innerWidth < 640);

  const tl = new Timeline({ duration: 10, steps: 10 });
  const trained = $derived(log.length > STEPS);
  const preset = $derived(Object.keys(CODE).find((k) => CODE[k] === code.trim()) ?? '');

  onMount(async () => {
    start = await loadData<Start>(LESSON, 'start');
    await run(false);
  });

  /** Replies that a reward must survive before it is worth training on. */
  const TRICKY: [string[], boolean, string][] = [
    [[], true, 'sword'],
    [['.'], true, 'dagger'],
    [Array.from({ length: 12 }, () => 'gold'), false, 'helmet'],
  ];

  function compiled(data: Start): Reward {
    const reward = compileReward(code, data.prices);
    TRICKY.forEach((r, i) => {
      try {
        reward(...r);
      } catch (e) {
        if (i === 0 && e instanceof CodeError) {
          throw new CodeError(`${e.message} The model can also send an empty reply.`);
        }
        throw e;
      }
    });
    return reward;
  }

  function generator(data: Start) {
    return train(smithyOf(data), policyOf(data), compiled(data), { beta: leash });
  }

  /** Forget the last run and show what the line would pay for the untrained replies. */
  function preview() {
    runId++;
    training = false;
    tl.reset();
    if (!start) return;
    try {
      const first = generator(start).next();
      if (!first.done) log = [first.value];
      failure = '';
    } catch (e) {
      if (!(e instanceof CodeError)) throw e;
      failure = e.message;
      log = [];
    }
  }

  async function run(play = true) {
    preview();
    if (!start || failure) return;
    const id = runId;
    training = true;
    const steps: Step[] = [];
    let since = performance.now();
    try {
      for (const step of generator(start)) {
        steps.push(step);
        if (performance.now() - since > 12) {
          // doctor-allow wall-clock: lets the browser breathe while it computes, not animation
          await new Promise((next) => setTimeout(next));
          if (id !== runId) return;
          since = performance.now();
        }
      }
    } catch (e) {
      if (!(e instanceof CodeError)) throw e;
      failure = e.message;
      training = false;
      return;
    }
    log = steps;
    training = false;
    if (prefersReducedMotion()) tl.seek(tl.duration);
    else if (play) tl.play();
  }

  function choose(value: string) {
    code = CODE[value];
    void run();
  }

  function edit(event: Event & { currentTarget: HTMLTextAreaElement }) {
    // Phones like to write curly quotes, which are not Python.
    code = event.currentTarget.value.replace(/[“”]/g, '"').replace(/[‘’]/g, "'");
    preview();
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key !== 'Enter') return;
    event.preventDefault(); // it is one line of Python
    void run();
  }

  function reset() {
    code = CODE.offer;
    leash = 0;
    void run(false);
  }

  const now = $derived(trained ? Math.round(tl.progress * STEPS) : 0);
  /** 64 replies are few, so the lines show the average of the last ten updates. */
  function smooth(key: 'reward' | 'good'): [number, number][] {
    return log.map((_, k) => {
      const part = log.slice(Math.max(0, k - 9), k + 1);
      return [k, part.reduce((a, s) => a + s[key], 0) / part.length];
    });
  }
  const paid = $derived(smooth('reward'));
  const good = $derived(smooth('good'));
  const line = (
    name: string,
    kind: 'prob' | 'vector',
    points: [number, number][],
  ): LineSeries[] => [{ name, kind, points }];
  /** The replies change ten times slower than the lines, so they can be read. */
  const shownAt = $derived(Math.floor(now / 10) * 10);
  const replies = $derived(log[shownAt]?.shown ?? []);
  const paidDomain = $derived.by((): [number, number] => {
    const all = paid.map((p) => p[1]);
    return [Math.min(0, ...all), Math.max(1, ...all)];
  });
  function trend(line: [number, number][]): string {
    const change = line[now][1] - line[0][1];
    if (Math.abs(change) < 0.02) return 'About as many';
    return change > 0 ? 'More' : 'Fewer';
  }
  const share = (v: number | undefined) => (v === undefined ? '…' : `${fmt(100 * v, 0)}%`);
  const ending = $derived(trained ? good[STEPS][1] : 0);
</script>

<svelte:window bind:innerWidth />

<Piece
  id="reward-lab"
  title="You pay, it learns"
  data="real"
  prompt="This reward pays one point for the right item and one for the right price. Press play and watch both charts. Then write a better one."
  source="lessons/m10_reinforcement_learning/l04_write_a_reward/write_a_reward.py"
  grid={false}
  onreset={reset}
>
  <div class="editor">
    <label for="reward-line">
      <span class="visually-hidden">Your reward, one line of Python, inside</span>
      <code>def reward(words, finished, customer):</code>
    </label>
    <div class="line">
      <code aria-hidden="true">return</code>
      <textarea
        id="reward-line"
        rows="3"
        maxlength="400"
        spellcheck="false"
        autocapitalize="off"
        autocomplete="off"
        aria-describedby="reward-problem"
        aria-invalid={failure !== ''}
        value={code}
        oninput={edit}
        {onkeydown}></textarea>
    </div>
    <div class="go">
      <Button variant="primary" onclick={() => run()} disabled={failure !== '' || start === null}>
        Train
      </Button>
      <p id="reward-problem" class:failure aria-live="polite">
        {#if failure}
          <b>Error:</b> {failure}
        {:else if training}
          Training on this line…
        {:else if !trained && start}
          Not trained yet. The points below are what your line pays today.
        {:else}
          Trained on this line.
        {/if}
      </p>
    </div>
  </div>

  <Scene timeline={tl} ready={trained} autoplay>
    {#snippet children()}
      <div class="charts">
        <figure>
          <figcaption>What you pay for</figcaption>
          <LineChart
            label="Average reward per reply during training"
            series={line('points per reply', 'prob', paid)}
            xLabel="update"
            xDomain={[0, STEPS]}
            yDomain={paidDomain}
            height={phone ? 130 : 190}
            legend="none"
            cursor={trained ? now : null}
            dimAfterCursor
            yFormat={(v) => fmt(v, 1)}
          />
        </figure>
        <figure>
          <figcaption>What you wanted</figcaption>
          <LineChart
            label="Share of good replies during training"
            series={line('good replies', 'vector', good)}
            xLabel="update"
            xDomain={[0, STEPS]}
            yDomain={[0, 1]}
            height={phone ? 130 : 190}
            legend="none"
            cursor={trained ? now : null}
            dimAfterCursor
            yFormat={(v) => `${fmt(100 * v, 0)}%`}
          />
        </figure>
      </div>
      <table>
        <caption>Replies after {shownAt} updates</caption>
        <thead>
          <tr>
            <th scope="col">wants</th>
            <th scope="col">the model says</th>
            <th scope="col" class="num">points</th>
            <th scope="col">good?</th>
          </tr>
        </thead>
        <tbody>
          {#each replies as r, i (i)}
            <tr class:second={i % 2 === 1}>
              <th scope="row">{r.customer}</th>
              <td class="says">{r.words.join(' ') || '(nothing)'}{r.finished ? '' : ' …'}</td>
              <td class="num">{fmt(r.reward, 2)}</td>
              <td class:good={r.good}>{r.good ? '✓ yes' : 'no'}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/snippet}
    {#snippet caption()}
      {#if !trained}
        The blacksmith before any training on your reward.
      {:else if now < 10}
        Each update writes 64 replies, 16 per customer, and learns from the points they got.
      {:else if now < STEPS}
        {trend(paid)} points and {trend(good).toLowerCase()} good replies than before training.
      {:else}
        After 200 updates: {fmt(paid[STEPS][1], 2)} points per reply, and {share(ending)} of the replies
        are what we wanted.
      {/if}
    {/snippet}
    {#snippet position()}
      update {now}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="points per reply" value={paid[now] ? fmt(paid[now][1], 2) : '…'} kind="prob" />
    <Readout label="good replies" value={share(good[now]?.[1])} kind="vector" large />
    <Goal
      id="m10-l04-reward"
      label="Write a line that ends with at least 90% good replies."
      met={trained && now === STEPS && ending >= 0.9}
      progress={trained ? Math.min(1, good[now][1] / 0.9) : 0}
      success="Now what you pay for and what you want are almost the same thing."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Try a reward" options={PRESETS} value={preset} onchange={choose} />
    <Segmented label="Leash β" options={LEASHES} bind:value={leash} onchange={() => run()} />
  {/snippet}
</Piece>

<style>
  .editor {
    margin-bottom: var(--sp-4);
    padding: var(--sp-3);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    font-size: var(--fs-0);
  }
  code {
    padding: 0;
    border: 0;
    background: none;
    color: var(--text-2);
    font-size: 1rem;
  }
  .line {
    display: flex;
    gap: var(--sp-2);
    padding-top: var(--sp-2);
    padding-left: 2ch;
    line-height: 1.5;
  }
  .line code {
    padding-top: 0.35rem;
  }
  textarea {
    flex: 1;
    min-width: 0;
    padding: 0.35rem 0.6rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 1rem;
    line-height: 1.5;
    resize: vertical;
  }
  textarea:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .go {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    margin-top: var(--sp-3);
  }
  .editor p {
    flex: 1;
    min-height: 3em;
    align-content: center;
    margin: 0;
    color: var(--text-2);
  }
  .editor p.failure {
    color: var(--text);
  }
  .charts {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
    gap: var(--sp-4);
  }
  figure {
    min-width: 0;
    margin: 0;
  }
  figcaption,
  caption {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    text-align: left;
  }
  table {
    width: 100%;
    margin: var(--sp-4) 0 0;
    border-collapse: collapse;
    font-size: var(--fs-0);
  }
  th,
  td {
    padding: var(--sp-1) var(--sp-3) var(--sp-1) 0;
    border-bottom: 1px solid var(--line);
    text-align: left;
    vertical-align: top;
    font-weight: 400;
  }
  thead th {
    color: var(--text-2);
  }
  .says {
    width: 100%;
    font-family: var(--font-mono);
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  td:last-child {
    white-space: nowrap;
  }
  .good {
    color: var(--c-vector);
  }
  /* The film is smaller than the page: fewer rows, so the text can be larger. */
  :global(.instrument.is-capture) :is(.second, .go) {
    display: none;
  }
  :global(.instrument.is-capture) textarea {
    height: 2.6rem;
  }
  :global(.instrument.is-capture) :global(.goal) {
    display: none;
  }
  @media (max-width: 40rem) {
    .second {
      display: none;
    }
    /* Three lines of room, so the table keeps its height while the replies change. */
    tbody td.says {
      height: 5.2em;
    }
  }
</style>
