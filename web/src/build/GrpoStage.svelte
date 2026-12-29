<!--
  GrpoStage: the right side of "Write GRPO yourself". It asks the learner's functions what they pay
  and push, and trains the lesson's blacksmith with them, round after round.
-->
<script lang="ts">
  import { onDestroy, untrack } from 'svelte';
  import { Button, LineChart, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import type { Start } from '@lessons/m10_reinforcement_learning/l04_write_a_reward/blacksmith';
  import type { Bench } from './exercise';
  import { GROUP, type GrpoStageSpec } from './grpo';
  import { STEPS, trainWith, type Round } from './grpo-run';

  let { bench }: { bench: Bench<GrpoStageSpec> } = $props();

  const LESSON = 'm10_reinforcement_learning/l04_write_a_reward';
  const LEASHES = [
    { value: 0, label: 'none' },
    { value: 0.04, label: '0.04' },
    { value: 0.3, label: '0.3' },
    { value: 1, label: '1' },
  ] as const;

  const spec = $derived(bench.step.stage);
  let beta = $state<number>(0);
  let points = $state.raw<number[] | null>(null);
  let pushes = $state.raw<number[] | null>(null);
  let log = $state.raw<Round[]>([]);
  let round = $state(0);
  let training = $state(false);

  const start = loadData<Start>(LESSON, 'start');
  let job = 0;
  onDestroy(() => job++);

  const numbers = (v: unknown): number[] | null =>
    Array.isArray(v) && v.every((x) => typeof x === 'number' || typeof x === 'boolean')
      ? v.map(Number)
      : null;

  /** What the learner's functions say about the eight replies. */
  async function score() {
    const mine = ++job;
    try {
      const paid = numbers(
        (await bench.python.draw({ ask: { r: ['reward', GROUP.map((w) => [w, 'shield'])] } })).r,
      );
      if (mine !== job) return;
      points = paid;
      if (!paid || spec.show !== 'push') return;
      const got = await bench.python.draw({ ask: { a: ['advantages', [[paid]]] } });
      if (mine === job) pushes = numbers(got.a?.[0]);
    } catch {
      // The worker was stopped; the next run asks again.
    }
  }

  async function train() {
    const mine = ++job;
    training = true;
    const rounds: Round[] = [];
    try {
      for await (const r of trainWith((q) => bench.python.draw(q), await start, beta)) {
        if (mine !== job) return;
        rounds.push(r);
        if (rounds.length % 4 === 1) {
          log = [...rounds];
          round = rounds.length - 1;
        }
      }
    } catch {
      // Stopped, as above.
    }
    if (mine !== job) return;
    training = false;
    log = rounds.length > STEPS ? rounds : [];
    round = Math.max(0, log.length - 1);
  }

  function clear() {
    job++;
    training = false;
    points = pushes = null;
    log = [];
  }
  $effect(() => {
    void bench.step.id;
    untrack(() => {
      clear();
      beta = spec.beta;
    });
  });
  $effect(() => {
    if (bench.version > 0) untrack(() => (spec.show === 'train' ? train() : score()));
  });

  function smooth(key: 'paid' | 'good'): [number, number][] {
    return log.map((_, k) => {
      const part = log.slice(Math.max(0, k - 9), k + 1);
      return [k, part.reduce((a, r) => a + r[key], 0) / part.length];
    });
  }
  const paid = $derived(smooth('paid'));
  const good = $derived(smooth('good'));
  const top = $derived(Math.ceil(Math.max(1, ...paid.map((p) => p[1]))));
  const now = $derived(log[round]);
  const percent = (v: number) => `${fmt(100 * v, 0)}%`;
  const signed = (v: number) => (v > 0 ? `+${fmt(v, 2)}` : fmt(v, 2));
  const verdict = $derived.by(() => {
    if (log.length <= STEPS) return '';
    const g = good[STEPS][1];
    const said = `After ${STEPS} rounds: ${fmt(paid[STEPS][1], 2)} points per reply, and ${percent(g)} good replies.`;
    if (g >= 0.9) return `${said} What you pay for and what you want have come together.`;
    if (g < 0.2) return `${said} The model learned to collect points, not to serve customers.`;
    return said;
  });
</script>

{#if spec.show !== 'train'}
  <p class="lead">Eight replies of the untrained model to a customer who wants a shield.</p>
  <ul>
    {#each GROUP as words, i (i)}
      <li class:has-push={spec.show === 'push'}>
        <span class="says">{words.join(' ')}</span>
        <span class="num">{points ? `${fmt(points[i], 2)} pts` : '?'}</span>
        {#if spec.show === 'push'}
          <span class="track" aria-hidden="true">
            {#if pushes}
              <span
                class:up={pushes[i] > 0}
                style:left={`${50 + Math.max(-50, Math.min(0, pushes[i] * 33))}%`}
                style:width={`${Math.min(50, Math.abs(pushes[i]) * 33)}%`}
              ></span>
            {/if}
          </span>
          <b><span class="visually-hidden">push </span>{pushes ? signed(pushes[i]) : '?'}</b>
        {/if}
      </li>
    {/each}
  </ul>
  <p class="foot">
    {spec.show === 'pay'
      ? 'A sword costs 30, a shield 20, a helmet 15 and a dagger 10. The points come from your code.'
      : 'To the right: more likely. To the left: less likely.'}
  </p>
{:else}
  <div class="charts">
    <figure>
      <figcaption>What you pay for</figcaption>
      <LineChart
        label="Average points per reply during training"
        series={[{ name: 'points per reply', kind: 'prob', points: paid }]}
        xLabel="round"
        xDomain={[0, STEPS]}
        yDomain={[0, top]}
        height={150}
        legend="none"
        cursor={log.length ? round : null}
        yFormat={(v) => fmt(v, 1)}
      />
    </figure>
    <figure>
      <figcaption>What you wanted</figcaption>
      <LineChart
        label="Share of good replies during training"
        series={[{ name: 'good replies', kind: 'vector', points: good }]}
        xLabel="round"
        xDomain={[0, STEPS]}
        yDomain={[0, 1]}
        height={150}
        legend="none"
        cursor={log.length ? round : null}
        yFormat={percent}
      />
    </figure>
  </div>
  <ul class="talk">
    {#each now?.shown ?? [] as r, i (i)}
      <li>
        <span class="who">{r.customer}</span>
        <span class="says">{r.words.join(' ') || '(nothing)'}{r.finished ? '' : ' …'}</span>
        <span class="num">{fmt(r.points, 2)} pts</span>
        <span class:good={r.good}>{r.good ? '✓ good' : 'not good'}</span>
      </li>
    {:else}
      <li class="empty">
        {training ? 'Training…' : 'The training starts here as soon as your functions work.'}
      </li>
    {/each}
  </ul>
  <p class="foot" role="status">{training ? 'Training with your code…' : verdict}</p>
  <div class="controls">
    {#if log.length > STEPS}
      <Slider label="Round" bind:value={round} min={0} max={STEPS} step={1} format={String} />
      <Button variant="quiet" onclick={train}>Train again</Button>
    {/if}
    {#if spec.leash}
      <Segmented
        label="Leash β"
        options={LEASHES}
        bind:value={beta}
        onchange={() => bench.version > 0 && train()}
      />
    {/if}
  </div>
{/if}

<style>
  .lead,
  .foot {
    margin: 0;
    color: var(--text-2);
    font-size: var(--fs-0);
  }
  .foot {
    min-height: 3em;
    margin-top: var(--sp-3);
  }
  ul {
    margin: var(--sp-3) 0 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  li {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 5.5rem;
    align-items: center;
    gap: var(--sp-1) var(--sp-3);
    padding: var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
  }
  li.has-push {
    grid-template-columns: minmax(0, 1fr) 5.5rem 7rem 3.5rem;
  }
  .talk li {
    grid-template-columns: 4rem minmax(0, 1fr) 5.5rem 5rem;
  }
  .talk li.empty {
    display: block;
    min-height: 8rem;
    color: var(--text-2);
  }
  .num,
  b {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .who,
  .num {
    color: var(--text-2);
  }
  .good {
    color: var(--c-vector);
  }
  .track {
    position: relative;
    height: 1.1rem;
    background: linear-gradient(var(--line-strong) 0 0) center / 1px 100% no-repeat;
  }
  .track span {
    position: absolute;
    inset-block: 0.2rem;
    border-radius: 3px 0 0 3px;
    background: var(--c-neg);
  }
  .track .up {
    border-radius: 0 3px 3px 0;
    background: var(--c-pos);
  }
  .charts {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
    gap: var(--sp-3);
  }
  figure {
    min-width: 0;
    margin: 0;
  }
  figcaption {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3) var(--sp-5);
    margin-top: var(--sp-3);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  @media (max-width: 34rem) {
    li.has-push {
      grid-template-columns: 5.5rem minmax(0, 1fr) 3.5rem;
    }
    .has-push .says {
      grid-column: 1 / -1;
    }
    .has-push .num {
      text-align: left;
    }
    .talk li {
      grid-template-columns: 4rem 1fr auto;
    }
    .talk .says {
      grid-column: 1 / -1;
      grid-row: 2;
      min-height: 3em;
    }
  }
</style>
