<!--
  The test of paired endings. The learner sees a beginning and two endings, chooses one, and then
  sees how much more likely the model finds one than the other.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON } from './story';

  interface Pair {
    skill: string;
    beginning: string;
    right: string;
    wrong: string;
    margin: number;
    correct: boolean;
  }
  let pairs = $state.raw<Pair[]>([]);
  let skill = $state('who is who');
  let index = $state(0);
  let guess = $state<string | null>(null);
  const isOpen = $derived(guess !== null);

  onMount(async () => {
    pairs = (await loadData<{ pairs: Pair[] }>(LESSON, 'evaluation')).pairs;
  });

  const skills = $derived([...new Set(pairs.map((p) => p.skill))]);
  const group = $derived(pairs.filter((p) => p.skill === skill));
  const pair = $derived(group[index]);
  const tally = $derived(
    skills.map((name) => {
      const own = pairs.filter((p) => p.skill === name);
      return { name, right: own.filter((p) => p.correct).length, of: own.length };
    }),
  );
  /** The sensible ending changes sides in no obvious order, so its place gives nothing away. */
  const endings = $derived(
    pair
      ? [1, 2, 5, 7].includes(index)
        ? [pair.right, pair.wrong]
        : [pair.wrong, pair.right]
      : [],
  );
  const times = $derived(pair ? Math.exp(Math.abs(pair.margin)) : 1);
  const favorite = $derived(pair ? (pair.correct ? pair.right : pair.wrong) : '');
  const factor = (x: number) =>
    x >= 10000 ? 'over 10,000' : x >= 10 ? Math.round(x).toLocaleString('en-US') : fmt(x, 1);

  function change(name: string) {
    skill = name;
    index = 0;
    guess = null;
  }
  function next() {
    index = (index + 1) % group.length;
    guess = null;
  }
</script>

<Piece
  id="ending-judge"
  title="Which ending does the model expect?"
  data="real"
  prompt="Guess which ending the model finds more likely, then look. In “who is who”, every story comes twice, with the roles swapped."
  source="lessons/m13_capstones/c03_train_your_own_llm/evaluate.py"
  width="text"
  grid={false}
  onreset={() => change('who is who')}
>
  {#if pair}
    <p class="beginning">{pair.beginning} <span class="gap">…</span></p>
    <div class="endings">
      {#each endings as ending (ending)}
        <button
          type="button"
          class="ending"
          class:is-favorite={isOpen && ending === favorite}
          class:is-guess={ending === guess}
          onclick={() => (guess = ending)}
        >
          …{ending}{#if ending === guess}<small>your guess</small>{/if}
        </button>
      {/each}
    </div>
    <p class="verdict" aria-live="polite">
      {#if isOpen}
        The model finds “{favorite.trim()}” {factor(times)} times more likely{guess === favorite
          ? ', as you guessed'
          : ', not the one you picked'}.
        {pair.correct ? 'That is the sensible ending.' : 'That is the wrong ending.'}
      {:else}
        Pick one to see the model's answer.
      {/if}
    </p>
  {:else}
    <p class="verdict">Loading…</p>
  {/if}

  {#snippet readout()}
    {#each tally as t (t.name)}
      <Readout label={t.name} value={`${t.right} of ${t.of}`} />
    {/each}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Skill"
      value={skill}
      options={skills.length ? skills : ['who is who']}
      onchange={change}
    />
    <Button onclick={next} disabled={!pair}>Next pair</Button>
    <span class="count">{index + 1} of {group.length || 8}</span>
  {/snippet}
</Piece>

<style>
  .beginning {
    margin: 0 0 var(--sp-4);
    min-height: 3.2em;
    font-family: var(--font-body);
    font-size: var(--fs-2);
    line-height: 1.6;
  }
  .gap {
    color: var(--text-3);
  }
  .endings {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--sp-3);
  }
  .ending {
    min-height: 3rem;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    cursor: pointer;
  }
  .ending:hover {
    border-color: var(--text-2);
  }
  .ending.is-guess {
    border-color: var(--text);
  }
  .ending small {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .ending.is-favorite {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 22%, transparent);
  }
  .verdict {
    margin: var(--sp-4) 0 0;
    min-height: 3.2em;
    color: var(--text-2);
  }
  .count {
    align-self: center;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
