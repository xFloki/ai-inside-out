<!--
  DigitLab: draw a digit and watch the small CNN of this lesson read it.
  The network (9,098 parameters, exported by export.py) runs in the browser on
  every stroke; each tile is one feature map.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import {
    Piece,
    Segmented,
    Slider,
    Toggle,
    Button,
    Readout,
    Legend,
    BarList,
    registerPiece,
  } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import PixelMap from './PixelMap.svelte';
  import {
    CHANNELS,
    DEMO_DURATION,
    DEMO_PATHS,
    LESSON,
    SIZE,
    centerLikeMnist,
    demoInk,
    forward,
    fromPixels,
    shiftImage,
    stroke,
    strokePath,
    weightsFromTensors,
    type Weights,
  } from './cnn';

  interface Sample {
    index: number;
    label: number;
    predicted: number;
    confidence: number;
    pixels: number[];
  }
  interface Samples {
    examples: Sample[];
    mistakes: Sample[];
  }

  const ID = 'digit-lab';
  /** The MNIST digit shown before the learner draws anything. */
  const START = '7';
  const blank = () => new Float32Array(SIZE * SIZE);

  let weights = $state.raw<Weights | null>(null);
  let samples = $state.raw<Samples | null>(null);
  let failed = $state('');

  let ink = $state.raw<Float32Array>(blank());
  /** Where the ink came from: your pen, or MNIST (already centered, with a known label). */
  let source = $state<{ kind: 'pen' } | { kind: 'mnist'; label: number; note: string }>({
    kind: 'pen',
  });
  let example = $state('');
  let shift = $state(0);
  let center = $state(true);
  let stage = $state<'relu' | 'pool'>('relu');
  let mistake = $state(-1);
  let demo = $state(0);

  let resolveReady: (value: boolean) => void = () => {};
  const ready = new Promise<boolean>((resolve) => (resolveReady = resolve));

  onMount(() => {
    Promise.all([loadTensors(LESSON, 'weights'), loadData<Samples>(LESSON, 'samples')])
      .then(([tensors, data]) => {
        weights = weightsFromTensors(tensors);
        samples = data;
        showExample(START);
        resolveReady(true);
      })
      .catch((error: Error) => (failed = error.message));
    // The filmed clip: a scripted pen draws a 2, then a 7.
    return registerPiece(ID, {
      duration: DEMO_DURATION,
      async seek(t: number) {
        ink = demoInk(t);
        source = { kind: 'pen' };
        await tick();
      },
      ready,
    });
  });

  const empty = $derived(ink.every((v) => v === 0));
  const input = $derived.by(() => {
    const placed = source.kind === 'pen' && center ? centerLikeMnist(ink) : ink;
    return shift === 0 ? placed : shiftImage(placed, shift);
  });
  const acts = $derived(weights ? forward(weights, input) : null);
  const predicted = $derived(acts ? acts.probs.indexOf(Math.max(...acts.probs)) : -1);
  const peak1 = $derived(acts ? Math.max(1e-6, ...acts.conv1) : 1);
  const peak2 = $derived(acts ? Math.max(1e-6, ...acts.conv2) : 1);

  const layers = $derived.by(() => {
    if (!acts) return [];
    const [c1, c2] = CHANNELS;
    const pooled = stage === 'pool';
    return [
      {
        title: `Layer 1: 8 filters over the input`,
        size: pooled ? SIZE / 2 : SIZE,
        count: c1,
        data: pooled ? acts.pool1 : acts.conv1,
        peak: peak1,
      },
      {
        title: `Layer 2: 16 filters over the 8 pooled maps of layer 1`,
        size: pooled ? SIZE / 4 : SIZE / 2,
        count: c2,
        data: pooled ? acts.pool2 : acts.conv2,
        peak: peak2,
      },
    ];
  });

  // ── Pen ──
  let last: { x: number; y: number } | null = null;

  function cell(event: PointerEvent) {
    const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) / rect.width) * SIZE,
      y: ((event.clientY - rect.top) / rect.height) * SIZE,
    };
  }

  function draw(from: { x: number; y: number }, to: { x: number; y: number }) {
    const next = source.kind === 'pen' ? ink.slice() : blank();
    stroke(next, from.x, from.y, to.x, to.y);
    ink = next;
    source = { kind: 'pen' };
    example = '';
  }

  function onpointerdown(event: PointerEvent) {
    (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    last = cell(event);
    draw(last, last);
  }

  function onpointermove(event: PointerEvent) {
    if (!last) return;
    const now = cell(event);
    draw(last, now);
    last = now;
  }

  function onpointerup() {
    last = null;
  }

  // ── Buttons ──
  function clear() {
    ink = blank();
    source = { kind: 'pen' };
    example = '';
  }

  function showExample(digit: string) {
    const sample = samples?.examples.find((s) => s.label === Number(digit));
    if (!sample) return;
    ink = fromPixels(sample.pixels);
    source = { kind: 'mnist', label: sample.label, note: 'from the MNIST test set' };
    example = digit;
  }

  function showMistake() {
    if (!samples) return;
    mistake = (mistake + 1) % samples.mistakes.length;
    const sample = samples.mistakes[mistake];
    ink = fromPixels(sample.pixels);
    source = { kind: 'mnist', label: sample.label, note: 'a test digit the network gets wrong' };
    example = '';
  }

  function drawForMe() {
    const digit = demo % 2 === 0 ? '2' : '7';
    demo++;
    const next = blank();
    strokePath(next, DEMO_PATHS[digit]);
    ink = next;
    source = { kind: 'pen' };
    example = '';
  }

  function reset() {
    showExample(START);
    shift = 0;
    center = true;
    stage = 'relu';
    mistake = -1;
    demo = 0;
  }
</script>

<Piece
  id={ID}
  title="A convolutional network reads your digit"
  data="real"
  prompt="Draw a digit in the square. Then load the 7 and drag “Shift” to +8 px: the maps slide and the answer breaks."
  source="lessons/m02_neural_networks/l05_cnn/model.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !acts || !weights}
    <p class="status">Loading the network…</p>
  {:else}
    <div class="lab">
      <div class="top">
        <div class="pad-col">
          <p class="cap">
            draw here (28 × 28 pixels){source.kind === 'mnist'
              ? ': your first stroke replaces this digit'
              : ''}
          </p>
          <div
            class="pad"
            role="application"
            aria-label="Drawing pad. Use a mouse, a finger or a pen; the buttons below load digits without drawing."
            {onpointerdown}
            {onpointermove}
            {onpointerup}
            onpointercancel={onpointerup}
          >
            <PixelMap
              values={ink}
              rows={SIZE}
              cols={SIZE}
              kind="token"
              max={1}
              label="Your drawing"
            />
            {#if empty}
              <span class="hint">draw a digit</span>
            {/if}
          </div>
        </div>

        <div class="seen-col">
          <p class="cap">what the network gets</p>
          <div class="seen">
            <PixelMap
              values={input}
              rows={SIZE}
              cols={SIZE}
              kind="token"
              max={1}
              label="The input after centering and shifting"
            />
          </div>
          <p class="note">
            {#if source.kind === 'mnist'}
              {source.note}, labeled {source.label}
            {:else if center}
              scaled into a 20 × 20 box and centered, as MNIST digits are
            {:else}
              exactly as drawn
            {/if}
          </p>
        </div>

        <div class="out-col">
          <p class="cap">probability of each digit</p>
          <div class="bars">
            {#each [0, 5] as from (from)}
              <BarList
                label={`Probability the network gives to the digits ${from} to ${from + 4}`}
                kind="prob"
                max={1}
                labelWidth="1.5rem"
                items={Array.from(acts.probs.slice(from, from + 5), (p, i) => ({
                  label: String(from + i),
                  value: p,
                }))}
                format={(p) => fmtPct(p, 0)}
              />
            {/each}
          </div>
        </div>
      </div>

      {#each layers as layer, l (l)}
        <div class="layer" class:is-second={l === 1}>
          <p class="cap">
            {layer.title}
            <span class="dim">
              · {layer.count} maps of {layer.size} × {layer.size}{stage === 'pool'
                ? ', after pooling'
                : ''}{l === 0 ? ', each under its filter' : '; an empty map found nothing'}
            </span>
          </p>
          <div class="tiles" class:is-small={l === 1}>
            {#each { length: layer.count } as _, c (c)}
              <div class="tile">
                {#if l === 0}
                  <span class="number">{c + 1}</span>
                  <div class="filter" title={`Filter ${c + 1}: its nine weights`}>
                    <PixelMap
                      values={weights.conv1W.subarray(c * 9, c * 9 + 9)}
                      rows={3}
                      cols={3}
                      diverging
                      label={`Weights of filter ${c + 1}`}
                    />
                  </div>
                {/if}
                <PixelMap
                  values={layer.data.subarray(
                    c * layer.size * layer.size,
                    (c + 1) * layer.size * layer.size,
                  )}
                  rows={layer.size}
                  cols={layer.size}
                  kind="vector"
                  max={layer.peak}
                  label={`Layer ${l + 1}, feature map ${c + 1}`}
                  describe={(r, k, v) =>
                    `map ${c + 1}, row ${r + 1}, column ${k + 1}: ${fmt(v, 2)}`}
                />
              </div>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  {/if}

  {#snippet readout()}
    <Readout
      label="the network says"
      value={predicted < 0 ? '–' : String(predicted)}
      kind="prob"
      large
      hint={empty ? 'for a blank image' : undefined}
    />
    <Readout label="confidence" value={acts ? fmtPct(acts.probs[predicted], 0) : '–'} kind="prob" />
    {#if source.kind === 'mnist'}
      <Readout label="true label" value={String(source.label)} kind="token" />
    {/if}
    <Legend
      items={[
        { kind: 'pos', label: 'positive weight' },
        { kind: 'neg', label: 'negative weight' },
        { kind: 'vector', label: 'activation' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Load an MNIST digit"
      value={example}
      options={['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']}
      onchange={showExample}
    />
    <Slider
      label="Shift"
      bind:value={shift}
      min={-8}
      max={8}
      step={1}
      format={(v) => `${v > 0 ? '+' : ''}${v} px`}
      kind="token"
    />
    <Segmented
      label="Show maps"
      bind:value={stage}
      options={[
        { value: 'relu', label: 'After ReLU' },
        { value: 'pool', label: 'After pooling' },
      ]}
    />
    <Toggle label="Center my drawing" bind:checked={center} />
    <Button onclick={drawForMe}>Draw one for me</Button>
    <Button variant="quiet" onclick={clear}>Clear</Button>
    <Button variant="quiet" onclick={showMistake}>Show a mistake</Button>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
  .lab {
    display: grid;
    gap: var(--sp-5);
  }
  .top {
    display: grid;
    grid-template-columns: minmax(0, 15rem) minmax(0, 8rem) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .cap {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .dim {
    color: var(--text-3);
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    line-height: 1.4;
    color: var(--text-3);
  }
  .pad {
    position: relative;
    touch-action: none;
    cursor: crosshair;
    border-radius: var(--r-chip);
    outline: 1px solid var(--line-strong);
  }
  .pad:focus-visible {
    outline: var(--focus);
  }
  .hint {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    color: var(--text-3);
    pointer-events: none;
  }
  .tiles {
    display: grid;
    grid-template-columns: repeat(8, minmax(0, 1fr));
    gap: var(--sp-2);
  }
  .tiles.is-small {
    grid-template-columns: repeat(16, minmax(0, 1fr));
  }
  .tile {
    display: grid;
    gap: var(--sp-1);
    justify-items: center;
  }
  .tile > :global(canvas) {
    width: 100%;
  }
  .number {
    font-size: var(--fs-00);
    line-height: 1;
    color: var(--text-2);
  }
  /* The film is 720px high: it shows the first layer whole instead of cutting the second one. */
  :global(html.is-capture) .is-second {
    display: none;
  }
  .filter {
    width: min(100%, 2rem);
  }
  @media (max-width: 46rem) {
    .top {
      grid-template-columns: minmax(0, 1fr) minmax(0, 0.55fr);
    }
    .out-col {
      grid-column: 1 / -1;
    }
    .bars {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: var(--sp-4);
    }
    .tiles {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .tiles.is-small {
      grid-template-columns: repeat(8, minmax(0, 1fr));
    }
  }
</style>
