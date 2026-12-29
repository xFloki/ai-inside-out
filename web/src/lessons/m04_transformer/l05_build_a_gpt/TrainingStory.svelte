<!--
  From noise to language: the same prompt written by each saved checkpoint, next to the
  loss at that moment. The text was generated in Python by export.py, with the same
  seed for every checkpoint, so the only thing that changes between steps is training.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Scene, Step, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import LossCurve from './LossCurve.svelte';
  import { LESSON, type ModelInfo } from './types';

  // One step per checkpoint. The checkpoints are fixed by train.py (CHECKPOINT_STEPS).
  const STEPS = ['0', '25', '100', '250', '500', '1,000', '2,000', '4,000', '8,000'];
  const tl = new Timeline({ duration: STEPS.length * 2, steps: STEPS.map((s) => `step ${s}`) });

  let info = $state<ModelInfo | null>(null);
  let failure = $state<string | null>(null);

  const index = $derived(info ? Math.min(tl.step, info.checkpoints.length - 1) : 0);
  const checkpoint = $derived(info?.checkpoints[index]);
  // What to look for in the text of each checkpoint, written after reading the samples.
  const NOTES = [
    'Random parameters. Every character is about equally likely, so the text is noise.',
    'Spaces and line breaks now come at a believable rate. Common letters are more likely too, but their order is still random.',
    'Lines begin with capitals and end in a colon: the shape of a speaker name. A few very short words appear: "me", "or", "he".',
    'Chunks the length of words, separated by spaces, with short real words among them: "And", "me".',
    'Syllables you could pronounce, and small common words: "I", "of", "her", "my", "would".',
    'Most words are real, and a real character name opens a speech: MENENIUS.',
    'Name, colon, line break, speech. The layout of the play is right every time.',
    'Whole phrases hold together: "Thou hast now", "I hope to know".',
    'The end of training. Real words in the rhythm of verse, and still no meaning.',
  ];

  onMount(() => {
    loadData<ModelInfo>(LESSON, 'model')
      .then((data) => (info = data))
      .catch((error) => (failure = String(error)));
  });
</script>

<Piece
  id="noise-to-language"
  title="From noise to language"
  data="real"
  grid={false}
  prompt="Step through the checkpoints. At which step are about three of every four words real?"
  source="lessons/m04_transformer/l05_build_a_gpt/train.py"
  onreset={() => tl.reset()}
>
  {#if failure}
    <p class="status">Could not load the training log: {failure}</p>
  {:else if !info || !checkpoint}
    <p class="status">Loading the training log…</p>
  {:else}
    <Scene timeline={tl} ready={info !== null}>
      {#snippet children()}
        {#if info && checkpoint}
          <div class="story">
            <div class="chart">
              <LossCurve
                {info}
                {index}
                showTrain
                axes
                height={250}
                onpick={(i) => tl.goToStep(i)}
              />
              <Legend
                items={[
                  { kind: 'grad', label: 'loss on unseen text', mark: 'line' },
                  { kind: 'neutral', label: 'loss on training text', mark: 'line' },
                ]}
              />
            </div>
            <div class="sample" aria-label={`Text written at step ${checkpoint.step}`}>
              <span class="prompt">{info.sample_prompt}</span>{checkpoint.sample.slice(
                info.sample_prompt.length,
              )}
            </div>
          </div>
        {/if}
      {/snippet}
      {#snippet caption()}
        {#each NOTES as note, i (i)}
          <Step at={i}>{note}</Step>
        {/each}
      {/snippet}
    </Scene>
  {/if}

  {#snippet readout()}
    {#if checkpoint}
      <Readout label="training step" value={checkpoint.step.toLocaleString('en-US')} />
      <Readout label="loss on unseen text" value={fmt(checkpoint.val_loss, 2)} kind="grad" />
      <Readout
        label="like giving the right character"
        value={fmtPct(Math.exp(-checkpoint.val_loss), 1)}
        kind="prob"
        hint="every time"
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .story {
    display: grid;
    grid-template-columns: minmax(0, 4fr) minmax(0, 5fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .chart {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .sample {
    min-height: 20.5rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.8125rem;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .prompt {
    color: var(--c-token);
  }
  @media (max-width: 44rem) {
    .story {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
