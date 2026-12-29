<!--
  BetsMap: the four approaches of the lesson side by side. The learner picks a problem, bets on an
  approach, and reads why it fits or does not. Hand-made: the facts are sourced on the page.
-->
<script lang="ts">
  import { Piece } from '@kit';
  import { BETS, PROBLEMS, type BetId } from './bets';

  let problem = $state(0);
  let guess = $state<BetId | null>(null);

  const current = $derived(PROBLEMS[problem]);
  const right = $derived(guess === current.best);
  const bestName = $derived(BETS.find((b) => b.id === current.best)!.name);

  function pick(i: number) {
    problem = i;
    guess = null;
  }
</script>

<Piece
  id="bets-map"
  title="Four bets on what comes next"
  data="illustrative"
  prompt="Choose a problem, then press the approach you would bet on."
  source="web/src/lessons/m11_beyond_transformers/l03_frontier_tour/bets.ts"
  onreset={() => pick(0)}
  grid={false}
>
  <fieldset>
    <legend>Problem</legend>
    <div class="problems">
      {#each PROBLEMS as p, i (p.name)}
        <button type="button" aria-pressed={i === problem} onclick={() => pick(i)}>{p.name}</button>
      {/each}
    </div>
  </fieldset>

  <p class="answer" aria-live="polite">
    {#if guess === null}
      Which one fits “{current.name}”?
    {:else}
      <b>{right ? '✓ Good bet.' : `✗ We would bet on: ${bestName}.`}</b>
      {current.why}
    {/if}
  </p>

  <div class="bets">
    {#each BETS as bet (bet.id)}
      <button
        type="button"
        class="bet"
        class:is-best={guess !== null && bet.id === current.best}
        class:is-guess={bet.id === guess}
        aria-pressed={bet.id === guess}
        onclick={() => (guess = bet.id)}
      >
        <span class="name">{bet.name}</span>
        <span class="motto">{bet.bet}</span>
        <span class="row"><i>predicts</i>{bet.predicts}</span>
        <span class="row"><i>has shown</i>{bet.result}</span>
        <span class="row"><i>open doubt</i>{bet.doubt}</span>
        {#if bet.id === guess}
          <!-- On a phone the answer above the cards is out of sight, so it is repeated here. -->
          <span class="here" aria-hidden="true">
            <b>{right ? '✓ Good bet.' : `✗ We would bet on: ${bestName}.`}</b>
            {current.why}
          </span>
        {/if}
      </button>
    {/each}
  </div>
</Piece>

<style>
  fieldset {
    margin: 0 0 var(--sp-5);
    padding: 0;
    border: 0;
  }
  legend {
    margin-bottom: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .problems {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  button {
    font: inherit;
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    cursor: pointer;
    text-align: left;
  }
  button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .problems button {
    padding: var(--sp-2) var(--sp-3);
    font-size: var(--fs-0);
  }
  .problems button[aria-pressed='true'] {
    background: var(--text);
    color: var(--surface);
  }
  .bets {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
    gap: var(--sp-3);
  }
  .bet {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    padding: var(--sp-4);
    background: transparent;
  }
  .bet:hover {
    background: var(--surface-raised);
  }
  .bet.is-guess {
    border-color: var(--text);
  }
  .bet.is-best {
    border-color: var(--c-prob);
    box-shadow: inset 0 0 0 1px var(--c-prob);
  }
  .name {
    font-size: var(--fs-1);
    font-weight: 650;
  }
  .motto {
    font-size: var(--fs-1);
    line-height: 1.35;
    min-height: 2.7em;
  }
  .row {
    font-size: var(--fs-0);
    line-height: 1.4;
    color: var(--text-2);
  }
  .row i {
    display: block;
    font-style: normal;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .here {
    display: none;
    padding-top: var(--sp-2);
    border-top: 1px solid var(--line);
    font-size: var(--fs-0);
  }
  .answer {
    margin: 0 0 var(--sp-4);
    min-height: 3em;
    font-size: var(--fs-1);
  }
  @media (max-width: 40rem) {
    .motto {
      min-height: 0;
    }
    .here {
      display: block;
    }
  }
</style>
