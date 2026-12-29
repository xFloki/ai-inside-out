<script module lang="ts">
  export const meta = {
    name: 'Piece, Scene, Step and controls',
    group: 'Frame and time',
    summary:
      'The instrument frame with a stepped scene inside. The picture is a function of the timeline, so play, step, scrub, keyboard and capture all work.',
    usage: `<Piece id="wave" title="A wave, step by step" data="illustrative" prompt="…" onreset={reset}>
  <Scene duration={9} steps={['Sample', 'Scale', 'Shift']}>
    {#snippet children(tl)} …draw from tl.step and tl.stepT… {/snippet}
    {#snippet caption()} <Step at={0}>…</Step> {/snippet}
  </Scene>
  {#snippet controls()} <Slider … /> <Segmented … /> <Toggle … /> <Button …>…</Button> {/snippet}
  {#snippet readout()} <Readout … /> {/snippet}
</Piece>`,
  };
</script>

<script lang="ts">
  import {
    Piece,
    Scene,
    Step,
    Slider,
    Toggle,
    Segmented,
    Button,
    Readout,
    Legend,
    Timeline,
    ElementSize,
  } from '@kit';
  import { easeInOut, linspace } from '@core/math';
  import { fmt } from '@core/format';

  const tl = new Timeline({ duration: 9, steps: ['Sample', 'Scale', 'Shift'] });
  const box = new ElementSize(640, 260);

  let amplitude = $state(1.6);
  let frequency = $state(2);
  let showSamples = $state(true);
  let shape = $state<'sine' | 'square'>('sine');

  const H = 260;
  const xs = linspace(0, 1, 121);
  const wave = (x: number) => {
    const s = Math.sin(2 * Math.PI * frequency * x);
    return shape === 'sine' ? s : Math.sign(s) * Math.min(1, Math.abs(s) * 6);
  };

  // The whole picture derives from the timeline: nothing here uses timers.
  const scale = $derived(
    tl.step === 0 ? 1 : tl.step === 1 ? 1 + (amplitude - 1) * easeInOut(tl.stepT) : amplitude,
  );
  const shift = $derived(tl.step === 2 ? 0.6 * easeInOut(tl.stepT) : 0);
  const px = (x: number) => 16 + x * (box.width - 32);
  const py = (y: number) => H / 2 - (y * scale + shift) * 50;
  const path = $derived(
    xs.map((x, i) => `${i ? 'L' : 'M'}${px(x).toFixed(1)},${py(wave(x)).toFixed(1)}`).join(''),
  );
  const samples = $derived(linspace(0, 1, 25));

  function reset() {
    amplitude = 1.6;
    frequency = 2;
    showSamples = true;
    shape = 'sine';
    tl.reset();
  }
</script>

<Piece
  id="kit-piece-demo"
  title="A wave, step by step"
  data="illustrative"
  prompt="Press play, then drag the scrubber backwards. Arrow keys step when the scene has focus."
  source="web/src/kit/demos/01-piece.demo.svelte"
  onreset={reset}
>
  <Scene timeline={tl} speeds>
    {#snippet children()}
      <div use:box.observe>
        <svg
          width={box.width}
          height={H}
          role="img"
          aria-label="A wave that is scaled and then shifted"
        >
          <line x1={px(0)} x2={px(1)} y1={H / 2} y2={H / 2} stroke="var(--grid-strong)" />
          <path
            d={path}
            fill="none"
            stroke="var(--c-vector)"
            stroke-width="2"
            stroke-linejoin="round"
          />
          {#if showSamples}
            {#each samples as x (x)}
              <circle
                cx={px(x)}
                cy={py(wave(x))}
                r="3.5"
                fill="var(--c-token)"
                stroke="var(--surface)"
                stroke-width="2"
              />
            {/each}
          {/if}
        </svg>
      </div>
    {/snippet}
    {#snippet caption()}
      <Step at={0}>Start with the raw signal and a handful of samples taken from it.</Step>
      <Step at={1}>
        Scaling multiplies every value by the amplitude. The zero crossings stay where they were.
      </Step>
      <Step at={2}>
        Shifting adds the same number to every value. The shape does not change at all.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="scale" value={`×${fmt(scale)}`} kind="vector" />
    <Readout label="shift" value={fmt(shift)} kind="vector" />
    <Legend
      items={[
        { kind: 'vector', label: 'signal', mark: 'line' },
        { kind: 'token', label: 'samples', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider label="Amplitude" bind:value={amplitude} min={0.2} max={2} step={0.1} kind="vector" />
    <Slider
      label="Frequency"
      bind:value={frequency}
      min={1}
      max={6}
      step={1}
      format={(v) => `${v} Hz`}
    />
    <Segmented
      label="Shape"
      bind:value={shape}
      options={[
        { value: 'sine', label: 'Sine' },
        { value: 'square', label: 'Square' },
      ]}
    />
    <Toggle label="Samples" bind:checked={showSamples} />
    <Button variant="quiet" onclick={() => tl.goToStep(2)}>Jump to shift</Button>
  {/snippet}
</Piece>
