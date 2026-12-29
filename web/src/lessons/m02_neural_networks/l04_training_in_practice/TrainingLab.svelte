<!--
  TrainingLab: six small experiments from experiments.py, one chart each.
  Every experiment changes one training choice and keeps the rest fixed.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, LineChart, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtAuto } from '@core/format';
  import { LESSON } from './optimizers';

  interface Curve {
    step: number[];
    loss: number[];
  }
  interface Experiments {
    initialization: {
      depth: number;
      width: number;
      runs: { activation: string; gain: number; label: string; std: number[] }[];
    };
    optimizers: { learning_rates: number[]; runs: (Curve & { optimizer: string; lr: number })[] };
    batch_size: { n: number; lr: number; runs: (Curve & { batch_size: number })[] };
    schedule: { lr: number; batch_size: number; runs: (Curve & { schedule: string })[] };
    normalization: { runs: (Curve & { inputs: string; lr: number })[] };
    dropout: {
      n_train: number;
      runs: { dropout: number; step: number[]; train: number[]; val: number[] }[];
    };
  }

  type Tab =
    'initialization' | 'normalization' | 'batch_size' | 'schedule' | 'dropout' | 'optimizers';

  let data = $state.raw<Experiments | null>(null);
  let failed = $state('');
  let tab = $state<Tab>('initialization');

  onMount(() => {
    loadData<Experiments>(LESSON, 'experiments')
      .then((d) => (data = d))
      .catch((error: Error) => (failed = error.message));
  });

  const pairs = (xs: number[], ys: number[]) => xs.map((x, i): [number, number] => [x, ys[i]]);
  const last = (xs: number[]) => xs[xs.length - 1];
  const tail = (xs: number[], n = 25) =>
    xs.slice(-n).reduce((a, b) => a + b, 0) / Math.min(n, xs.length);

  const bestStep = (run: { step: number[]; val: number[] }) =>
    run.step[run.val.indexOf(Math.min(...run.val))];

  interface View {
    series: LineSeries[];
    xLabel: string;
    yLabel: string;
    logY: boolean;
    label: string;
    says: string;
  }

  const view = $derived.by((): View | null => {
    if (!data) return null;
    if (tab === 'initialization') {
      const tanh = data.initialization.runs.filter((r) => r.activation === 'tanh');
      const relu = data.initialization.runs.filter((r) => r.activation === 'relu');
      const layers = tanh[0].std.map((_, i) => i + 1);
      const kinds = ['neutral', 'vector', 'neutral'] as const;
      return {
        series: tanh.map((run, i) => ({
          name: `${run.label} (variance ${run.gain} / n)`,
          kind: kinds[i],
          dashed: i === 0,
          points: pairs(layers, run.std),
        })),
        xLabel: 'layer',
        yLabel: 'size of the activations (standard deviation)',
        logY: true,
        label: 'Size of the activations after each of 10 tanh layers, for three starting scales',
        says:
          `1,000 random inputs pushed through 10 tanh layers of 100 neurons, before any training. ` +
          `Weights that start too small shrink the signal at every layer: ${fmtAuto(last(tanh[0].std))} is left after layer 10. ` +
          `Too large, and about a third of the neurons end up beyond 0.9 or -0.9, where tanh is nearly flat, while the gradient grows about 4 times on its way back to the first layer. ` +
          `With ReLU the right variance is 2 / n: at 1 / n the signal falls to ${fmtAuto(last(relu[0].std))}, at 2 / n it holds at ${fmtAuto(last(relu[1].std))}.`,
      };
    }
    if (tab === 'normalization') {
      const [rawFast, rawSlow, standardized] = data.normalization.runs;
      return {
        series: [
          {
            name: `raw inputs, lr ${rawFast.lr}`,
            kind: 'neutral',
            points: pairs(rawFast.step, rawFast.loss),
          },
          {
            name: `raw inputs, lr ${rawSlow.lr}`,
            kind: 'neutral',
            dashed: true,
            points: pairs(rawSlow.step, rawSlow.loss),
          },
          {
            name: `standardized, lr ${standardized.lr}`,
            kind: 'grad',
            points: pairs(standardized.step, standardized.loss),
          },
        ],
        xLabel: 'step',
        yLabel: 'training loss',
        logY: true,
        label: 'Training loss with raw and with standardized inputs',
        says:
          `The same two-moons data, with the second input in awkward units (multiplied by 20, shifted by 50). ` +
          `With raw inputs and lr 0.1 the loss sticks at ${fmt(last(rawFast.loss), 3)}, which is ln 2: the network answers 0.5 for every point. ` +
          `At lr ${rawSlow.lr} it zigzags across a ravine and is still at ${fmt(last(rawSlow.loss), 3)} at the end. Standardized to mean 0 and standard deviation 1, the same network reaches ${fmt(last(standardized.loss), 3)}.`,
      };
    }
    if (tab === 'batch_size') {
      const [small, medium, full] = data.batch_size.runs;
      return {
        series: [
          {
            name: `batch of ${small.batch_size}`,
            kind: 'grad',
            points: pairs(small.step, small.loss),
          },
          {
            name: `batch of ${medium.batch_size}`,
            kind: 'neutral',
            dashed: true,
            points: pairs(medium.step, medium.loss),
          },
          {
            name: `all ${full.batch_size} points`,
            kind: 'neutral',
            points: pairs(full.step, full.loss),
          },
        ],
        xLabel: 'step',
        yLabel: 'loss on all training points',
        logY: true,
        label: 'Training loss by step for three batch sizes',
        says:
          `Same network, same learning rate; only the number of points behind each gradient changes. ` +
          `A batch of ${small.batch_size} jitters and averages ${fmt(tail(small.loss), 3)} at the end, against ${fmt(tail(full.loss), 3)} for the full batch, ` +
          `but each of its steps costs ${full.batch_size / small.batch_size} times less. That trade is why large datasets are trained in mini-batches.`,
      };
    }
    if (tab === 'schedule') {
      const [constant, cosine] = data.schedule.runs;
      return {
        series: [
          {
            name: 'constant learning rate',
            kind: 'neutral',
            points: pairs(constant.step, constant.loss),
          },
          { name: 'cosine decay to 0', kind: 'grad', points: pairs(cosine.step, cosine.loss) },
        ],
        xLabel: 'step',
        yLabel: 'loss on all training points',
        logY: true,
        label: 'Training loss with a constant and with a decaying learning rate',
        says:
          `Batches of ${data.schedule.batch_size} and a learning rate of ${data.schedule.lr}: fast at first, but every step is noisy. Held constant, the noise never dies down: ` +
          `the loss averages ${fmt(tail(constant.loss), 3)} over the last 100 steps. Let the learning rate glide to zero and the steps shrink with it: ${fmt(tail(cosine.loss), 3)}.`,
      };
    }
    if (tab === 'dropout') {
      const [plain, dropped] = data.dropout.runs;
      return {
        series: [
          { name: 'validation, no dropout', kind: 'neutral', points: pairs(plain.step, plain.val) },
          {
            name: 'training, no dropout',
            kind: 'neutral',
            dashed: true,
            points: pairs(plain.step, plain.train),
          },
          {
            name: 'validation, dropout 0.5',
            kind: 'grad',
            points: pairs(dropped.step, dropped.val),
          },
          {
            name: 'training, dropout 0.5',
            kind: 'grad',
            dashed: true,
            points: pairs(dropped.step, dropped.train),
          },
        ],
        xLabel: 'step',
        yLabel: 'loss',
        logY: true,
        label: 'Training and validation loss with and without dropout',
        says:
          `A network with 4,417 parameters and only ${data.dropout.n_train} noisy training points. Without dropout it memorizes them (training loss ${fmtAuto(last(plain.train))}) ` +
          `and its validation loss climbs to ${fmt(last(plain.val), 2)}. With half of the hidden units silenced at every step it ends at ${fmt(last(dropped.val), 2)}. ` +
          `Dropout slows overfitting; it does not stop it. The best validation loss came early in both: at step ${bestStep(plain)} without dropout, at step ${bestStep(dropped)} with it.`,
      };
    }
    // The same marks as in the race above: gray SGD, solid momentum, dashed Adam.
    const kinds = { sgd: 'neutral', momentum: 'param', adam: 'param' } as const;
    const names = { sgd: 'SGD', momentum: 'momentum', adam: 'Adam' } as const;
    return {
      series: data.optimizers.runs.map((run) => ({
        name: `${names[run.optimizer as keyof typeof names]}, lr ${run.lr}`,
        kind: kinds[run.optimizer as keyof typeof kinds],
        dashed: run.optimizer === 'adam',
        points: pairs(run.step, run.loss),
      })),
      xLabel: 'step',
      yLabel: 'training loss',
      logY: true,
      label: 'Training loss of a small network with three optimizers',
      says:
        `The race again, on a real network with 337 parameters instead of 2. After 300 steps: ` +
        data.optimizers.runs
          .map((run) => `${names[run.optimizer as keyof typeof names]} ${fmtAuto(last(run.loss))}`)
          .join(', ') +
        `. Each ran at the best of ${data.optimizers.learning_rates.length} learning rates between ${Math.min(...data.optimizers.learning_rates)} and ${Math.max(...data.optimizers.learning_rates)}. The order is the one the ravine predicts.`,
    };
  });
</script>

<Piece
  id="training-lab"
  title="One change at a time"
  data="real"
  prompt="Open “Normalization”, then “Dropout”. There the colored lines are the fix, and the gray ones are what it fixes."
  source="lessons/m02_neural_networks/l04_training_in_practice/experiments.py"
  onreset={() => (tab = 'initialization')}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !view}
    <p class="status">Loading…</p>
  {:else}
    <LineChart
      label={view.label}
      series={view.series}
      xLabel={view.xLabel}
      yLabel={view.yLabel}
      logY={view.logY}
      height={300}
      yFormat={fmtAuto}
      xFormat={(v) => fmt(v, 0)}
      legend="legend"
    />
    <p class="says">{view.says}</p>
  {/if}

  {#snippet controls()}
    <Segmented
      label="Experiment"
      bind:value={tab}
      options={[
        { value: 'initialization', label: 'Initialization' },
        { value: 'normalization', label: 'Normalization' },
        { value: 'batch_size', label: 'Batch size' },
        { value: 'schedule', label: 'Schedule' },
        { value: 'dropout', label: 'Dropout' },
        { value: 'optimizers', label: 'Optimizers' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
  .says {
    margin: var(--sp-4) 0 0;
    max-width: 70ch;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
</style>
