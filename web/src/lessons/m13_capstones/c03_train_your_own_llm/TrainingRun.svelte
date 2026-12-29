<!--
  The training run: the loss curve, and the same beginning continued by the model as it was at six
  moments of the training. Both are exported from the real run.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON } from './story';

  interface Run {
    evals: { step: number; train_loss: number; val_loss: number }[];
    prompt: string;
    samples: { step: number; val_loss: number; text: string }[];
  }
  let run = $state.raw<Run | null>(null);
  let index = $state(1);
  onMount(async () => {
    run = await loadData<Run>(LESSON, 'run');
  });

  const sample = $derived(run?.samples[index]);
  const markers = $derived(
    run?.samples.map((s) => ({ x: s.step, y: s.val_loss, label: '', kind: 'grad' as const })) ?? [],
  );
  const thousands = (v: number) => v.toLocaleString('en-US');
  const series = $derived(
    run
      ? [
          {
            name: 'training stories',
            kind: 'neutral' as const,
            dashed: true,
            points: run.evals.map((e): [number, number] => [e.step, e.train_loss]),
          },
          {
            name: 'held-out stories',
            kind: 'grad' as const,
            points: run.evals.map((e): [number, number] => [e.step, e.val_loss]),
          },
        ]
      : [],
  );
</script>

<Piece
  id="training-run"
  title="Six moments of one training run"
  data="real"
  prompt="Drag through the training. When do words appear? When do sentences? When does a sentence follow from the one before?"
  source="lessons/m13_capstones/c03_train_your_own_llm/train.py"
  grid={false}
  onreset={() => (index = 1)}
>
  {#if run && sample}
    <div class="layout">
      <LineChart
        label="Loss on training and held-out stories during training"
        {series}
        xLabel="training step"
        yLabel="loss"
        height={270}
        cursor={sample.step}
        {markers}
        xFormat={thousands}
        yFormat={(v) => fmt(v, 1)}
      />
      <p class="sample"><strong>{run.prompt}</strong>{sample.text}</p>
    </div>
  {:else}
    <p class="status">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout label="training steps" value={sample ? thousands(sample.step) : '–'} />
    <Readout
      label="loss on held-out stories"
      value={sample ? fmt(sample.val_loss, 2) : '–'}
      kind="grad"
      large
    />
    <Readout
      label="choosing among"
      value={sample ? `${fmt(Math.exp(sample.val_loss), 1)} tokens` : '–'}
      hint="perplexity"
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Moment of the training"
      bind:value={index}
      min={0}
      max={(run?.samples.length ?? 6) - 1}
      step={1}
      format={(i) => (run ? `step ${thousands(run.samples[i].step)}` : '')}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-5);
  }
  .sample {
    margin: 0;
    min-height: 12rem;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .status {
    color: var(--text-2);
  }
  @media (max-width: 46rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
    .sample {
      min-height: 15rem;
    }
  }
</style>
