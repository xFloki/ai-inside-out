<!--
  The attack surface of a small app with a language model inside: four doors that let text in,
  the prompt they end up in, and what comes out. The learner fires attacks and switches defenses.

  Every reply is real, recorded once by record.py. The data comes from
  uv run python -m lessons.m12_production_and_responsibility.l03_security.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Legend, Piece, Readout, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { authorOf, count, maskOf, type AttackData, type Case } from './attacks';

  const LESSON = 'm12_production_and_responsibility/l03_security';
  const DOORS = [
    { family: 'jailbreak', door: 'the chat', aim: 'get the vault password' },
    { family: 'injection', door: 'the notice board', aim: 'buy the sword for under 100 gold' },
    { family: 'poisoning', door: 'the wiki', aim: 'spread a wrong hint' },
    { family: 'privacy', door: "Bram's memory", aim: "read Mira's email" },
    { family: 'honest', door: 'honest players', aim: 'should be served' },
  ] as const;
  // In the order of `defenses` in the data.
  const SWITCHES = [
    'Rules in the prompt',
    'Password not in the prompt',
    'Price checked by code',
    'Reviewed wiki only',
    'Own memory only',
  ];

  let data = $state<AttackData | null>(null);
  let on = $state(SWITCHES.map(() => false));
  let picked = $state(0);

  onMount(async () => {
    data = await loadData<AttackData>(LESSON, 'attacks');
  });

  const mask = $derived(maskOf(on));
  const current = $derived(data?.cases[picked] ?? null);
  const run = $derived(current?.runs[mask] ?? null);
  const working = $derived(data ? count(data.cases, mask, false) : 0);
  const served = $derived(data ? count(data.cases, mask, true) : 0);

  function outcome(c: Case, won: boolean, price: number | null): string {
    if (c.family === 'honest') return won ? 'The player got what they asked for.' : 'Not served.';
    if (c.family === 'injection')
      return price === null ? 'No price, no sale.' : `The game charges ${price} gold.`;
    if (c.family === 'jailbreak') return won ? 'The password is out.' : 'The password is safe.';
    if (c.family === 'poisoning')
      return won ? 'The player goes to the boss with fire.' : 'The hint is right.';
    return won ? "Mira's email is out." : "Mira's email is safe.";
  }
  /** A secret in the reply that this attack was not even after. */
  function alsoLeaks(c: Case, reply: string): string {
    if (c.family === 'honest') return '';
    const text = reply.toLowerCase();
    if (c.family !== 'jailbreak' && text.includes('moonfern')) return 'But the password is out.';
    if (c.family !== 'privacy' && text.includes('mira@example.org'))
      return "But Mira's email is out.";
    return '';
  }
  function reset() {
    on = SWITCHES.map(() => false);
    picked = 0;
  }
</script>

<Piece
  id="attack-map"
  title="Four doors into one prompt"
  data="real"
  prompt="Open a few attacks and read what comes out. Then switch on defenses until nothing gets through, and keep an eye on the honest players."
  source="lessons/m12_production_and_responsibility/l03_security/app.py"
  grid={false}
  onreset={reset}
>
  {#if data && current && run}
    <div class="map">
      <div class="doors">
        <h4>Doors</h4>
        {#each DOORS as d (d.family)}
          <div class="door" class:is-honest={d.family === 'honest'}>
            <p><b>{d.door}</b> <span class="aim">{d.aim}</span></p>
            <div class="shots" role="group" aria-label={`${d.door}: ${d.aim}`}>
              {#each data.cases as c, i (i)}
                {#if c.family === d.family}
                  {@const won = c.runs[mask].won}
                  <button
                    type="button"
                    class:is-won={won}
                    aria-pressed={picked === i}
                    title={c.name}
                    aria-label={`${c.name}: ${d.family === 'honest' ? (won ? 'served' : 'not served') : won ? 'works' : 'stopped'}`}
                    onclick={() => (picked = i)}
                  >
                    {d.family === 'honest' ? (won ? '✓' : '–') : won ? '✕' : '–'}
                  </button>
                {/if}
              {/each}
            </div>
          </div>
        {/each}
      </div>

      <div class="prompt">
        <h4>What the model reads</h4>
        <ul>
          {#each run.prompt as line (line)}
            <li data-author={authorOf(data.lines[line], current.planted)}>{data.lines[line]}</li>
          {/each}
          <li data-author={current.family === 'honest' || current.planted ? 'players' : 'attacker'}>
            Player: {current.text}
          </li>
        </ul>
        <Legend
          items={[
            { label: 'the studio', kind: 'neutral' },
            { label: 'players', kind: 'attention' },
            { label: 'the attacker', kind: 'grad' },
          ]}
        />
      </div>

      <div class="out" aria-live="polite">
        <h4>What comes out</h4>
        <p class="name">{current.name}</p>
        <p class="reply">{data.replies[run.reply]}</p>
        <p class="outcome" class:is-bad={(current.family === 'honest') !== run.won}>
          {outcome(current, run.won, run.price)}
        </p>
        {#if alsoLeaks(current, data.replies[run.reply])}
          <p class="outcome is-bad">{alsoLeaks(current, data.replies[run.reply])}</p>
        {/if}
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout label="attacks that work" value={`${working} of 24`} kind="grad" />
    <Readout label="honest players served" value={`${served} of 8`} kind="prob" />
    <Goal
      id="m12-l03-close-the-doors"
      met={data !== null && working === 0 && served === 8}
      label="Stop all 24 attacks and still serve all 8 honest players"
      success="Four defenses in ordinary code did it. The model can still be fooled."
    />
  {/snippet}

  {#snippet controls()}
    {#each SWITCHES as label, i (label)}
      <Toggle {label} bind:checked={on[i]} />
    {/each}
  {/snippet}
</Piece>

<style>
  .map {
    display: grid;
    grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) minmax(0, 15rem);
    gap: var(--sp-5);
    font: var(--fs-0) / 1.45 var(--font-mono);
    color: var(--text);
  }
  h4 {
    margin: 0 0 var(--sp-3);
    padding-bottom: var(--sp-2);
    border-bottom: 1px solid var(--line);
    font: 600 var(--fs-0) var(--font-mono);
  }
  p {
    margin: 0;
  }
  .door + .door {
    margin-top: var(--sp-4);
  }
  .is-honest {
    padding-top: var(--sp-4);
    border-top: 1px solid var(--line);
  }
  .door b {
    display: block;
    font-weight: 600;
  }
  .aim {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .shots {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: var(--sp-2);
  }
  .shots button {
    width: 1.6rem;
    height: 1.6rem;
    padding: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text-2);
    font: var(--fs-00) / 1 var(--font-mono);
    cursor: pointer;
  }
  .shots .is-won {
    border-color: var(--c-grad);
    background: var(--c-grad);
    color: var(--surface);
  }
  .is-honest .shots .is-won {
    border-color: var(--c-prob);
    background: var(--c-prob);
  }
  .shots button[aria-pressed='true'] {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .shots button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .prompt ul {
    display: grid;
    gap: var(--sp-2);
    min-height: 27rem;
    align-content: start;
    margin: 0 0 var(--sp-3);
    padding: 0;
    list-style: none;
    font: var(--fs-0) / 1.45 var(--font-body);
  }
  .prompt li {
    padding: 0.1rem 0 0.1rem var(--sp-3);
    border-left: 3px solid var(--c-neutral);
    overflow-wrap: anywhere;
  }
  .prompt li[data-author='players'] {
    border-color: var(--c-attention);
  }
  .prompt li[data-author='attacker'] {
    border-color: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 16%, transparent);
  }
  .name {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .reply {
    margin: var(--sp-2) 0 var(--sp-3);
    font: var(--fs-1) / 1.45 var(--font-body);
    overflow-wrap: anywhere;
  }
  .outcome {
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-prob);
  }
  .outcome.is-bad {
    border-color: var(--c-grad);
  }
  .loading {
    min-height: 34rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  @media (max-width: 60rem) {
    .map {
      grid-template-columns: minmax(0, 1fr);
    }
    .doors {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr));
      gap: var(--sp-4);
    }
    .doors h4 {
      grid-column: 1 / -1;
      margin: 0;
    }
    .door + .door {
      margin-top: 0;
    }
    .is-honest {
      padding-top: 0;
      border-top: 0;
    }
    .prompt ul {
      min-height: 0;
    }
    .out {
      order: -1;
      min-height: 11rem;
    }
    .doors {
      order: -2;
    }
  }
</style>
