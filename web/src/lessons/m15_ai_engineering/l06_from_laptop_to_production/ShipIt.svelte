<!--
  Pick a change and send it through the gates one at a time: tests, container, 32 answers, live.
  What each gate says is what it printed when changes.py ran it for real.
  Data: web/public/data/m15_ai_engineering/l06_from_laptop_to_production/gates.json and live.json
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { GATES, LESSON, swapAfter, type Gate, type Gates, type Live } from './production';

  const SMALLER = 'smaller model';
  const CHANGES = [
    { id: 'simpler check', label: 'Simplify a check', note: 'one condition less' },
    { id: 'new prompt file', label: 'Prompt in a new file', note: 'the old one stays' },
    { id: 'explain first', label: 'Ask for a reason', note: 'one more sentence' },
    { id: 'shorter prompt', label: 'Shorter prompt', note: 'without the examples' },
    { id: SMALLER, label: 'A smaller model', note: 'at the same address' },
  ];
  const GATE: Record<Gate, { title: string; note: string }> = {
    tests: { title: 'Tests', note: 'no model' },
    container: { title: 'Container', note: 'build and start' },
    answers: { title: '32 messages', note: 'the real model' },
    live: { title: 'Live', note: 'after the release' },
  };

  const SAYS = {
    passed: 'passes',
    failed: 'fails',
    warned: 'worse',
    released: 'released',
    skipped: 'does not run',
  };

  let gates = $state<Gates | null>(null);
  let live = $state<Live | null>(null);
  let chosen = $state('new prompt file');
  let done = $state(0);

  onMount(async () => {
    [gates, live] = await Promise.all([
      loadData<Gates>(LESSON, 'gates'),
      loadData<Live>(LESSON, 'live'),
    ]);
  });

  interface Stop {
    gate: Gate;
    state: 'passed' | 'failed' | 'warned' | 'skipped' | 'released';
    seconds: number | null;
    says: string;
  }

  const stops = $derived.by((): Stop[] => {
    if (!gates || !live) return [];
    const results = gates.changes[chosen];
    if (chosen === SMALLER) {
      // Nothing was pushed, so no gate ran. changes.py ran them by hand afterwards.
      const nothing = { state: 'skipped' as const, seconds: null, says: 'nothing was pushed' };
      const after = live.notes.slice(swapAfter(live.notes));
      const people = after.filter((note) => note.problem !== null).length;
      const byHand = results.answers!.says;
      return [
        { gate: 'tests', ...nothing },
        { gate: 'container', ...nothing },
        { gate: 'answers', ...nothing, says: `nothing was pushed. By hand, later: ${byHand}` },
        {
          gate: 'live',
          state: 'warned',
          seconds: null,
          says: `${people} of ${after.length} messages went to a person. Before: none`,
        },
      ];
    }
    const list: Stop[] = [];
    for (const gate of GATES) {
      const result = results[gate];
      if (!result) continue;
      const state = result.passed ? 'passed' : 'failed';
      list.push({ gate, state, seconds: result.seconds, says: result.says });
      if (!result.passed) return list;
    }
    list.push({
      gate: 'live',
      state: 'released',
      seconds: null,
      says: 'we did not measure this one live',
    });
    return list;
  });
  const seen = $derived(stops.slice(0, done));
  const last = $derived(seen.at(-1) ?? null);
  const finished = $derived(stops.length > 0 && done >= stops.length);
  const seconds = $derived(seen.reduce((sum, stop) => sum + (stop.seconds ?? 0), 0));
  const edit = $derived(
    chosen === SMALLER ? ['  nothing in the repository'] : (gates?.edits[chosen] ?? []),
  );
  const verdict = $derived.by(() => {
    if (!last) return 'on your laptop';
    if (last.state === 'failed') return `stopped: ${GATE[last.gate].title.toLowerCase()}`;
    if (last.state === 'warned') return 'live, and worse';
    return last.gate === 'live' ? 'live' : 'on its way';
  });

  function pick(id: string) {
    chosen = id;
    done = 0;
  }
</script>

<Piece
  id="ship-it"
  title="How far does this change get?"
  data="real"
  prompt="Press “Next gate” until the change stops. Then try the others: which one goes live without meeting a gate?"
  source="lessons/m15_ai_engineering/l06_from_laptop_to_production/changes.py"
  grid={false}
  onreset={() => pick('new prompt file')}
>
  <div class="ship">
    <div class="changes" role="group" aria-label="The change">
      {#each CHANGES as change (change.id)}
        <button
          type="button"
          class:is-chosen={change.id === chosen}
          aria-pressed={change.id === chosen}
          onclick={() => pick(change.id)}
        >
          {change.label}<small>{change.note}</small>
        </button>
      {/each}
    </div>

    <div class="edit" aria-label="What changes">
      {#each edit as line, i (i)}
        <code class:is-out={line[0] === '-'} class:is-in={line[0] === '+'}>{line}</code>
      {/each}
    </div>

    <div class="go">
      <Button onclick={() => (done += 1)} disabled={finished || !stops.length}>Next gate</Button>
      <Button variant="quiet" onclick={() => (done = 0)} disabled={done === 0}>
        Back to the laptop
      </Button>
    </div>

    <ol class="track" aria-live="polite">
      {#each GATES as gate, i (gate)}
        {@const stop = seen[i]}
        <li class={stop?.state ?? 'waiting'} class:is-next={i === done && !finished}>
          <span class="head">
            <i class="lamp" aria-hidden="true"></i>
            <strong>{GATE[gate].title}</strong>
            <small>{GATE[gate].note}</small>
          </span>
          <span class="says">
            {#if stop}
              <em>
                {SAYS[stop.state]}
                {#if stop.seconds !== null}· {stop.seconds.toFixed(1)} s{/if}
              </em>
              {stop.says.replaceAll(/E\s{3,}/g, '')}
            {:else if last?.state === 'failed'}
              not reached
            {/if}
          </span>
        </li>
      {/each}
    </ol>
  </div>

  {#snippet readout()}
    <Readout label="the change is" value={verdict} large />
    <Readout label="time so far" value={`${seconds.toFixed(1)} s`} large />
  {/snippet}
</Piece>

<style>
  .ship {
    display: grid;
    gap: var(--sp-4);
  }
  .changes {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: var(--sp-2);
  }
  .changes button {
    display: grid;
    align-content: start;
    gap: 0.15rem;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: none;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.3;
    text-align: left;
    color: var(--text-2);
    cursor: pointer;
  }
  .changes button.is-chosen {
    border-color: var(--text);
    background: color-mix(in oklab, var(--text) 9%, var(--surface));
    color: var(--text);
  }
  .changes button:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 2px;
  }
  small {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .edit {
    display: grid;
    align-content: center;
    gap: 0.2rem;
    min-height: 7.2rem;
    padding: var(--sp-3) var(--sp-4);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  code {
    padding-left: 1.2em;
    border: 0;
    background: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    text-indent: -1.2em;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text-2);
  }
  code.is-in {
    color: var(--text);
  }

  .go {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3);
  }
  .track {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-3);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .track li {
    --lamp: var(--text-3);
    display: grid;
    grid-template-rows: auto 1fr;
    gap: var(--sp-3);
    min-height: 10rem;
    margin: 0;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-top: 3px solid var(--lamp);
    border-radius: var(--r-chip);
    color: var(--text-2);
  }
  .track li.passed {
    --lamp: var(--c-prob);
  }
  .track li.failed,
  .track li.warned {
    --lamp: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 12%, var(--surface));
  }
  .track li.is-next {
    border-style: dashed;
    border-top-style: solid;
    border-color: var(--text-2);
  }
  .head {
    display: grid;
    grid-template-columns: auto 1fr;
    align-items: center;
    gap: 0 var(--sp-2);
  }
  .head strong {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 500;
    color: var(--text);
  }
  .head small {
    grid-column: 2;
  }
  .lamp {
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 50%;
    border: 1.5px solid var(--lamp);
  }
  .passed .lamp,
  .failed .lamp,
  .warned .lamp {
    background: var(--lamp);
  }
  .says {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .waiting .says {
    color: var(--text-3);
  }
  .says em {
    display: block;
    margin-bottom: 0.3rem;
    font-style: normal;
    color: var(--text-2);
  }

  @media (max-width: 760px) {
    .changes {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .track {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-2);
    }
    .track li {
      grid-template-columns: 8.2rem minmax(0, 1fr);
      grid-template-rows: auto;
      min-height: 5.6rem;
      padding: var(--sp-2) var(--sp-3);
    }
    .head {
      align-content: start;
    }
    .edit {
      min-height: 9.6rem;
    }
  }
</style>
