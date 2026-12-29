<!--
  A spectrogram stores how loud each pitch is, not the timing of its waves. The learner listens to
  the same sentence rebuilt with random timing, with Griffin-Lim, and with a neural vocoder.

  The sounds come from sounds.bin and the errors from voices.json, both written by the export.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, LineChart, Piece, Readout, Segmented } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmtPct } from '@core/format';
  import SpectrogramView from './SpectrogramView.svelte';
  import { LESSON, SAMPLE_RATE, toFloat, type Voices } from './data';
  import { Player } from './player.svelte';
  import { spectrogram, toDecibels } from './spectral';

  const LABELS: Record<string, string> = {
    speech: 'original',
    griffin_0: 'random timing',
    griffin_3: '3 steps',
    griffin_100: '100 steps',
    neural: 'neural vocoder',
  };
  const SAYS: Record<string, string> = {
    speech: 'The recording.',
    griffin_0:
      'Random timing. The overlapping slices fight each other, so even the loudness comes out wrong. Can you still make out the words?',
    griffin_3: 'Three rounds of Griffin-Lim. The error has halved. Listen for a metallic ring.',
    griffin_100:
      'A hundred rounds. Nearly the same picture. Can you still tell it from the original?',
    neural:
      'HiFi-GAN, a network trained to turn mel pictures into sound. It got only 80 mel rows. Compare it with the original.',
  };
  /** 12 ms inside a vowel, where the wave repeats. */
  const FROM = 10_000;
  const COUNT = 192;

  const player = new Player();
  let sounds = $state.raw<Record<string, Tensor> | null>(null);
  let voices = $state.raw<Voices | null>(null);
  let name = $state('griffin_0');

  onMount(() => {
    void Promise.all([loadTensors(LESSON, 'sounds'), loadData<Voices>(LESSON, 'voices')]).then(
      ([s, v]) => {
        sounds = s;
        voices = v;
      },
    );
    return () => player.close();
  });

  const samples = $derived(sounds ? toFloat(sounds[name]!.data) : null);
  const original = $derived(sounds ? toFloat(sounds.speech!.data) : null);
  const picture = $derived(samples ? toDecibels(spectrogram(samples, 512, 160, 1024, 321)) : null);
  const voice = $derived(voices?.voices.find((v) => v.name === name));
  const points = (s: Float32Array | null) =>
    Array.from({ length: COUNT }, (_, i) => ({
      x: (i / SAMPLE_RATE) * 1000,
      y: s?.[FROM + i] ?? 0,
    }));
  /** One scale for all five voices: the tallest wave in the window, rounded up. */
  const peak = $derived(
    Math.ceil(
      10 *
        Math.max(
          0.1,
          ...Object.keys(LABELS).flatMap((key) =>
            Array.from(sounds?.[key]?.data.slice(FROM, FROM + COUNT) ?? [], (v) =>
              Math.abs(v / 32768),
            ),
          ),
        ),
    ) / 10,
  );
</script>

<Piece
  id="rebuild-voice"
  title="From the picture back to a voice"
  data="real"
  prompt="Press listen on “random timing”. Then climb towards the neural vocoder."
  source="lessons/m09_generative_media/l06_audio/griffin_lim.py"
  grid={false}
  onreset={() => {
    name = 'griffin_0';
    player.stop();
  }}
>
  <div class="stack">
    <SpectrogramView
      {picture}
      seconds={(samples?.length ?? SAMPLE_RATE) / SAMPLE_RATE}
      top={5000}
      height={220}
      label="Spectrogram of the {LABELS[name]} version"
    />
    <p class="name">12 milliseconds of the wave, inside the first vowel</p>
    <LineChart
      label="The original wave and the rebuilt wave"
      series={[
        { name: 'original', kind: 'neutral', points: points(original) },
        ...(name === 'speech'
          ? []
          : [{ name: 'rebuilt', kind: 'prob' as const, points: points(samples) }]),
      ]}
      xLabel="milliseconds"
      yLabel="pressure"
      yDomain={[-peak, peak]}
      height={170}
      legend="legend"
    />
    <p class="says">{SAYS[name]}</p>
  </div>

  {#snippet readout()}
    <Readout
      label="difference from the original spectrogram"
      value={voice ? fmtPct(voice.error, 0) : '…'}
      kind="grad"
      large
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Voice"
      bind:value={name}
      options={Object.entries(LABELS).map(([value, label]) => ({ value, label }))}
      onchange={() => player.stop()}
    />
    <Button
      disabled={!samples}
      onclick={() => (player.playing ? player.stop() : player.play(samples!))}
    >
      {player.playing ? 'Stop' : 'Listen'}
    </Button>
  {/snippet}
</Piece>

<style>
  .stack {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .name,
  .says {
    margin: 0;
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .says {
    font-family: var(--font-body);
    color: var(--inst-ink);
    min-height: 3em;
  }
</style>
