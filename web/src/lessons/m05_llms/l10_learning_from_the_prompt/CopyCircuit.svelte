<!--
  Copy circuit: two attention layers during training, on one string that repeats. Each step of
  the scene is a checkpoint. The learner picks a letter and sees where each layer looks from it.

  Data: copy.json from lessons/m05_llms/l10_learning_from_the_prompt/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Heatmap,
    LineChart,
    Readout,
    Goal,
    Timeline,
    ElementSize,
    kindMix,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type CopyFile } from './prompt';

  const N_CHECKPOINTS = 16;
  const START = 18; // the "k" that opens the fourth copy

  let data = $state.raw<CopyFile | null>(null);
  let failed = $state('');
  let picked = $state(START);

  const tl = new Timeline({ duration: 11.2, steps: N_CHECKPOINTS });

  onMount(() => {
    loadData<CopyFile>(LESSON, 'copy')
      .then((file) => (data = file))
      .catch((error: Error) => (failed = error.message));
  });

  const letters = $derived(data ? [...data.example] : []);
  const now = $derived(data?.two_layers[tl.step]);
  const step = $derived(data?.steps[tl.step] ?? 0);
  const LAYERS = ['First layer', 'Second layer'];
  const right = $derived(
    now ? letters.map((_, i) => i + 1 < letters.length && now.guess[i] === letters[i + 1]) : [],
  );
  const curves = $derived(
    data
      ? [
          {
            name: 'one layer',
            kind: 'neutral' as const,
            dashed: true,
            points: data.steps.map((s, i) => [s, data!.one_layer[i].repeat_accuracy] as const),
          },
          {
            name: 'two layers',
            kind: 'prob' as const,
            points: data.steps.map((s, i) => [s, data!.two_layers[i].repeat_accuracy] as const),
          },
        ]
      : [],
  );
  const box = new ElementSize(900, 700);
  const narrow = $derived(box.width < 560);
  /** On a phone only the letter that opens each copy has room on the maps. */
  const mapLabels = $derived(
    letters.map((letter, i) => (!narrow || i % data!.period === 0 ? letter : '')),
  );
  /** From the picked letter: the weight on the letter before it, and on those after its last copies. */
  const oneBack = $derived(now && picked > 0 ? now.attention[0][picked][picked - 1] : null);
  const afterLast = $derived.by(() => {
    if (!now || !data || picked < data.period) return null;
    let sum = 0;
    for (let i = picked - data.period + 1; i > 0; i -= data.period)
      sum += now.attention[1][picked][i];
    return sum;
  });
  const shade = (w: number) => kindMix('attention', 0.04 + 0.96 * w);
</script>

<Piece
  id="copy-circuit"
  title="A copying circuit appears"
  data="real"
  prompt="Press play and watch both maps around step 180. Then click any letter to see where each layer looks from it."
  source="lessons/m05_llms/l10_learning_from_the_prompt/copy_model.py"
  grid={false}
  onreset={() => {
    picked = START;
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={data !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !data || !now}
        <p class="status">Loading the training run…</p>
      {:else}
        <div class="strips" class:is-narrow={narrow} use:box.observe>
          <p class="row-name">the string, a new one for the model</p>
          <div class="strip" role="group" aria-label="Pick the letter that looks back">
            {#each letters as letter, i (i)}
              <button
                type="button"
                class="letter"
                class:is-on={i === picked}
                class:opens={i > 0 && i % data.period === 0}
                aria-pressed={i === picked}
                onclick={() => (picked = i)}
              >
                {letter}
              </button>
            {/each}
          </div>
          {#each LAYERS as name, layer (layer)}
            <p class="row-name">
              {name.toLowerCase()}: where “{letters[picked]}” looks
            </p>
            <div class="strip" aria-hidden="true">
              {#each letters as letter, i (i)}
                <span
                  class="letter"
                  class:opens={i > 0 && i % data.period === 0}
                  class:is-ahead={i > picked}
                  style:background={shade(now.attention[layer][picked][i])}
                  style:color={now.attention[layer][picked][i] > 0.5 ? 'var(--surface)' : undefined}
                >
                  {letter}
                </span>
              {/each}
            </div>
          {/each}
          <p class="row-name">the guess for the letter that comes next (green: right)</p>
          <div class="strip">
            {#each now.guess as guess, i (i)}
              <span
                class="letter guess"
                class:opens={i > 0 && i % data.period === 0}
                class:is-right={right[i]}
                class:is-on={i === picked}
              >
                {guess}
              </span>
            {/each}
          </div>
        </div>

        <div class="maps" class:is-narrow={narrow}>
          {#each LAYERS as name, layer (layer)}
            <section>
              <h4>{name}</h4>
              <Heatmap
                values={now.attention[layer]}
                rowLabels={mapLabels}
                colLabels={mapLabels}
                kind="attention"
                domain={[0, 1]}
                cellSize={12}
                minCellSize={4}
                selected={{ row: picked, col: picked }}
                onselect={(cell) => cell && (picked = cell.row)}
                showValues={false}
                legend={layer === 0}
                align="start"
                format={(v) => fmtPct(v, 0)}
                label={`${name} at step ${step}: rows are the letters that look, columns what they look at`}
              />
            </section>
          {/each}
          <section class="curve">
            <h4>Letters guessed right, from the second copy on</h4>
            <LineChart
              series={curves}
              label={`Share of predictable letters guessed right during training. At step ${step}: two layers ${fmtPct(now.repeat_accuracy, 0)}, one layer ${fmtPct(data.one_layer[tl.step].repeat_accuracy, 0)}.`}
              xLabel="training step"
              xDomain={[0, 1000]}
              yDomain={[0, 1]}
              yFormat={(v) => fmtPct(v, 0)}
              cursor={step}
              height={230}
              legend="legend"
            />
          </section>
        </div>
      {/if}
    {/snippet}
    {#snippet position()}
      step {step}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label={`first layer: “${letters[picked] ?? ''}” to the one before`}
      value={oneBack === null ? 'none yet' : fmtPct(oneBack, 0)}
      kind="attention"
    />
    <Readout
      label={`second layer: to what followed “${letters[picked] ?? ''}”`}
      value={afterLast === null ? 'none yet' : fmtPct(afterLast, 0)}
      kind="attention"
    />
    <Readout label="guessed right" value={now ? fmtPct(now.repeat_accuracy, 0) : '–'} kind="prob" />
    <div class="goal">
      <Goal
        id="m05-l10-find-the-jump"
        label="Stop at the first recorded step where all six guesses under the third copy are green."
        met={!tl.playing && step === 180}
        success="From step 170 to step 200 the share of right guesses goes from 29% to 75%. Inside the first copy it stays wrong: nobody could guess that."
      />
    </div>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .strips {
    display: grid;
    gap: var(--sp-1);
    margin-bottom: var(--sp-5);
    max-width: 50rem;
  }
  .row-name {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .strip {
    display: grid;
    grid-template-columns: repeat(24, minmax(0, 1fr));
    gap: 1px;
  }
  .strips.is-narrow .strip {
    grid-template-columns: repeat(12, minmax(0, 1fr));
  }
  .maps.is-narrow {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-4) var(--sp-3);
  }
  .maps.is-narrow .curve {
    grid-column: 1 / -1;
  }
  .letter {
    display: grid;
    place-items: center;
    min-width: 0;
    height: 1.75rem;
    padding: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: 2px;
    background: transparent;
  }
  .letter.opens {
    border-left: 3px solid var(--text-2);
  }
  button.letter {
    background: color-mix(in oklab, var(--c-token) 16%, var(--surface));
    cursor: pointer;
  }
  button.letter:hover {
    border-color: var(--c-token);
  }
  button.letter:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
    z-index: 1;
  }
  .letter.is-on {
    outline: 2px solid var(--text);
    outline-offset: -1px;
    font-weight: 700;
  }
  .letter.is-ahead {
    color: var(--text-3);
    border-style: dotted;
  }
  .guess {
    color: var(--text-3);
  }
  .guess.is-right {
    color: var(--text);
    background: color-mix(in oklab, var(--c-prob) 38%, var(--surface));
  }
  .maps {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-5);
    margin-bottom: var(--sp-3);
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .goal {
    display: contents;
  }
  :global(.instrument.is-capture) .goal {
    display: none;
  }
</style>
