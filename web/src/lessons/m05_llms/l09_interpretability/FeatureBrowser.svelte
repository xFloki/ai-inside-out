<!--
  Twelve features of the lesson's sparse autoencoder, picked by a fixed rule,
  with the text that activates each one most. The learner names them.

  Data: sae.json from lessons/m05_llms/l09_interpretability/export.py. The names
  are our own reading of the examples.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Button, Legend, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type SaeData } from './lens';

  /** Our reading of the examples. A feature without an entry is one we could not name. */
  const READING: Record<number, string> = {
    1756: 'A line break at the end of a line. Several of the strongest follow a speaker’s name, but most others do not.',
    1530: 'The first word of a line, when the sentence runs on from the line above.',
    979: 'The empty line that ends a speech.',
    1902: 'The first word of a line, after a pause in the line above.',
    702: 'A pronoun right after a word that opens a clause: as, though, while.',
  };
  const FIRST = 702;

  let sae = $state.raw<SaeData | null>(null);
  let selected = $state(FIRST);
  let revealed = $state(false);

  onMount(async () => {
    sae = await loadData<SaeData>(LESSON, 'sae');
  });

  const feature = $derived(sae?.features.find((f) => f.id === selected));
  const strongest = $derived(feature ? feature.examples[0].activation : 1);
  const visible = (s: string) => s.replaceAll('\n', '⏎');
  /** The marked token is often just a line break: make it wide enough to see. */
  const isBreak = (s: string) => s.trim() === '';

  function open(id: number) {
    selected = id;
    revealed = false;
  }
</script>

<Piece
  id="feature-browser"
  title="Name this feature"
  data="real"
  prompt="Read the marked tokens and decide what they share. Then compare with our reading. Not every feature has one."
  source="lessons/m05_llms/l09_interpretability/export.py"
  grid={false}
  onreset={() => open(FIRST)}
>
  {#if sae && feature}
    <div class="frame">
      <div class="panels">
        <div class="list" role="group" aria-label="Features">
          {#each sae.features as f (f.id)}
            <button
              type="button"
              class:is-on={f.id === selected}
              aria-pressed={f.id === selected}
              onclick={() => open(f.id)}
            >
              {f.id}
            </button>
          {/each}
        </div>
        <ol class="examples" aria-label={`Text that activates feature ${feature.id} most`}>
          {#each feature.examples as e, i (i)}
            <li>
              <span class="text">
                {visible(e.before.trimStart() || e.before)}<mark
                  class:is-break={isBreak(e.token)}
                  style:--strength={`${Math.round((e.activation / strongest) * 36)}%`}
                >
                  {visible(e.token)}
                </mark>{visible(e.after)}
              </span>
              <span class="value">{fmt(e.activation, 1)}</span>
            </li>
          {/each}
        </ol>
      </div>
    </div>
    <Legend
      items={[
        { kind: 'vector', label: 'brighter, larger number: stronger activation', mark: 'box' },
      ]}
    />
    <p class="reading" aria-live="polite">
      {#if revealed}
        {READING[selected] ??
          'We could not find one thing these share. Many features are like this.'}
      {:else}
        ⏎ is a line break. What do the marked tokens have in common?
      {/if}
    </p>
  {:else}
    <p class="loading">Loading the features…</p>
  {/if}

  {#snippet readout()}
    {#if sae && feature}
      <Readout
        label="fires on"
        hint={`of ${sae.n_tokens.toLocaleString('en-US')} tokens`}
        value={fmtPct(feature.frequency, 1)}
        kind="vector"
      />
      <Readout
        label="features in the dictionary"
        value={sae.report.n_features.toLocaleString('en-US')}
      />
      <Readout label="active per token" value={fmt(sae.report.active_per_token, 0)} />
      <Readout
        label="variance explained"
        hint="on its training text"
        value={fmtPct(sae.report.variance_explained, 0)}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Button variant="quiet" onclick={() => (revealed = !revealed)}>
      {revealed ? 'Hide our reading' : 'Show our reading'}
    </Button>
  {/snippet}
</Piece>

<style>
  .frame {
    container-type: inline-size;
  }
  .panels {
    display: grid;
    gap: var(--sp-4) var(--sp-5);
    margin-bottom: var(--sp-4);
  }
  @container (min-width: 40rem) {
    .panels {
      grid-template-columns: 9rem minmax(0, 1fr);
    }
  }
  .list {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(4rem, 1fr));
    align-content: start;
    gap: var(--sp-1);
  }
  .list button {
    padding: 0.45rem 0;
    font: 400 var(--fs-00) / 1 var(--font-mono);
    color: var(--text-2);
    background: var(--surface-raised);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .list button.is-on {
    color: var(--text);
    border-color: var(--c-vector);
  }
  .list button:focus-visible {
    outline: var(--focus);
  }
  .examples {
    max-width: 34rem;
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .examples li {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
    margin: 0;
    padding: 0.3rem 0;
    border-bottom: 1px solid var(--grid);
  }
  .text {
    min-width: 0;
    overflow-wrap: anywhere;
    color: var(--text-2);
    white-space: pre-wrap;
  }
  mark {
    padding: 0.1em 0;
    color: var(--text);
    background: color-mix(in oklab, var(--c-vector) var(--strength), transparent);
    border-radius: 2px;
  }
  mark.is-break {
    display: inline-block;
    min-width: 1.6em;
    font-size: 1.25em;
    line-height: 1.1;
    text-align: center;
  }
  .value {
    flex: none;
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .reading {
    min-height: 3em;
    margin: var(--sp-4) 0 0;
    font-family: var(--font-body);
    color: var(--text);
  }
  .loading {
    margin: 0;
    min-height: 300px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
