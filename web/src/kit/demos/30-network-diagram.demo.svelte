<script module lang="ts">
  export const meta = {
    name: 'NetworkDiagram',
    group: 'Data views',
    summary:
      'A layered network: nodes filled by their value, edges coloured by the sign of the weight, and a pulse that a Scene sends through one gap between layers at a time, forward or backward.',
    usage: `<NetworkDiagram label="A network with two hidden layers" layers={[2, 4, 3, 1]}
                layerLabels={['input', 'hidden 1', 'hidden 2', 'output']}
                weights={W} biases={b}              // W[l][j][i]: node i of layer l → node j of layer l + 1
                activations={a} maxActivation={1}   // leave a layer out to draw it empty
                flow={{ layer: tl.step, t: easeInOut(tl.stepT) }}                      // forward pulse
                // flow={{ layer, t, direction: 'backward' }} kind="grad"             // gradients
                bind:selected onhover={(node) => …} />`,
  };
</script>

<script lang="ts">
  import { Piece, Scene, Step, Slider, Toggle, Readout, Legend, Timeline, phase } from '@kit';
  import { createRng, randn } from '@core/rng';
  import { easeInOut, easeOut } from '@core/math';
  import { fmt } from '@core/format';
  import NetworkDiagram, { type NetworkFlow, type NetworkNodeRef } from '../NetworkDiagram.svelte';

  const LAYERS = [2, 4, 3, 1];
  const LAYER_LABELS = ['input', 'hidden 1', 'hidden 2', 'output'];
  const NODE_LABELS = [['x₁', 'x₂'], undefined, undefined, ['ŷ']];
  const TARGET = 1;
  const GAPS = LAYERS.length - 1;

  // Seeded weights: the same network on every machine and in every capture.
  const rng = createRng(11);
  const W = LAYERS.slice(1).map((n, l) =>
    Array.from({ length: n }, () => Array.from({ length: LAYERS[l] }, () => randn(rng) * 0.9)),
  );
  const B = LAYERS.slice(1).map((n) => Array.from({ length: n }, () => randn(rng) * 0.3));

  const forwardTl = new Timeline({
    duration: 7.5,
    steps: ['Input → hidden 1', 'Hidden 1 → hidden 2', 'Hidden 2 → output'],
  });
  const backwardTl = new Timeline({
    duration: 7.5,
    steps: ['Output → hidden 2', 'Hidden 2 → hidden 1', 'Hidden 1 → input'],
  });

  let x1 = $state(0.8);
  let x2 = $state(-0.5);
  let backward = $state(false);
  let selected = $state<NetworkNodeRef | null>(null);

  const tl = $derived(backward ? backwardTl : forwardTl);

  // A real forward pass (tanh units) and the backward pass of the loss ½(ŷ − target)².
  const pass = $derived.by(() => {
    const a: number[][] = [[x1, x2]];
    for (let l = 0; l < GAPS; l++) {
      a.push(
        W[l].map((row, j) => Math.tanh(row.reduce((sum, w, i) => sum + w * a[l][i], B[l][j]))),
      );
    }
    const y = a[GAPS][0];
    const grads: number[][] = Array.from({ length: LAYERS.length }, () => []);
    grads[GAPS] = [(y - TARGET) * (1 - y * y)];
    for (let l = GAPS - 1; l >= 0; l--) {
      grads[l] = a[l].map((value, i) => {
        const back = W[l].reduce((sum, row, j) => sum + row[i] * grads[l + 1][j], 0);
        // The inputs have no activation function to differentiate.
        return l === 0 ? back : back * (1 - value * value);
      });
    }
    return {
      a,
      grads,
      y,
      loss: 0.5 * (y - TARGET) ** 2,
      maxGrad: Math.max(...grads.flat().map(Math.abs)) || 1,
    };
  });

  // Inside a step the pulse crosses first, then the layer it reached takes its values.
  const travel = $derived(easeInOut(phase(tl.stepT, 0.04, 0.68)));
  const settle = $derived(easeOut(phase(tl.stepT, 0.66, 0.92)));
  const gap = $derived(backward ? GAPS - 1 - tl.step : tl.step);
  const flow = $derived<NetworkFlow | null>(
    tl.atEnd ? null : { layer: gap, t: travel, direction: backward ? 'backward' : 'forward' },
  );

  const values = $derived.by(() => {
    const full = backward ? pass.grads : pass.a;
    const reached = backward ? gap : gap + 1;
    return LAYERS.map((_, l) => {
      const before = backward ? l > reached : l < reached;
      if (before) return full[l];
      if (l === reached && settle > 0) return full[l].map((v) => v * settle);
      return undefined;
    });
  });

  // Going backward the prediction is already there; going forward it appears when the last layer settles.
  const outputKnown = $derived(backward || (tl.step === GAPS - 1 && settle >= 1));
  const picked = $derived.by(() => {
    if (!selected) return 'none';
    const v = (backward ? pass.grads : pass.a)[selected.layer][selected.index];
    return `${LAYER_LABELS[selected.layer]} · ${selected.index + 1} = ${fmt(v, 3)}`;
  });

  function reset() {
    x1 = 0.8;
    x2 = -0.5;
    backward = false;
    selected = null;
    forwardTl.reset();
    backwardTl.reset();
  }
</script>

<Piece
  id="kit-network-diagram"
  title="A small network, one layer at a time"
  data="illustrative"
  prompt="Press play to send the input through the network. Then hover a node or an edge, and switch to the backward pass."
  source="web/src/kit/demos/30-network-diagram.demo.svelte"
  onreset={reset}
>
  {#key backward}
    <Scene timeline={tl}>
      {#snippet children()}
        <NetworkDiagram
          label={`A network with layers of ${LAYERS.join(', ')} nodes, during a ${backward ? 'backward' : 'forward'} pass`}
          layers={LAYERS}
          layerLabels={LAYER_LABELS}
          nodeLabels={NODE_LABELS}
          weights={W}
          biases={B}
          activations={values}
          maxActivation={backward ? pass.maxGrad : 1}
          kind={backward ? 'grad' : 'vector'}
          valueLabel={backward ? 'gradient' : 'activation'}
          {flow}
          bind:selected
          height={300}
        />
      {/snippet}
      {#snippet caption()}
        {#if backward}
          <Step at={0}>
            The error at the output is sent back along the same edges, each scaled by its weight.
          </Step>
          <Step at={1}>
            Every hidden node adds up what its outgoing edges brought back: that is its share of the
            error.
          </Step>
          <Step at={2}>
            At the input the pass ends. Each weight now knows which way to move to lower the loss.
          </Step>
        {:else}
          <Step at={0}>
            Each hidden node takes a weighted sum of the two inputs, adds its bias and squashes the
            result with tanh.
          </Step>
          <Step at={1}>
            The second hidden layer does the same with the four values it receives.
          </Step>
          <Step at={2}>The output node combines the last three values into one prediction.</Step>
        {/if}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout label="prediction" hint="ŷ" value={outputKnown ? fmt(pass.y, 3) : '–'} kind="vector" />
    <Readout label="target" value={fmt(TARGET, 3)} />
    <Readout label="loss" value={outputKnown ? fmt(pass.loss, 4) : '–'} kind="grad" />
    <Readout label="selected" value={picked} />
    <Legend
      items={[
        { kind: 'pos', label: 'positive weight', mark: 'line' },
        { kind: 'neg', label: 'negative weight', mark: 'line' },
        backward
          ? { kind: 'grad', label: 'gradient', mark: 'dot' }
          : { kind: 'vector', label: 'activation', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider label="Input x₁" bind:value={x1} min={-1} max={1} step={0.05} kind="vector" />
    <Slider label="Input x₂" bind:value={x2} min={-1} max={1} step={0.05} kind="vector" />
    <Toggle label="Backward pass" bind:checked={backward} />
  {/snippet}
</Piece>
