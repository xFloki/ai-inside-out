<script module lang="ts">
  export const meta = {
    name: 'PixelMap',
    group: 'Data views',
    summary:
      'A grid of numbers painted on a canvas, one pixel per cell: images, feature maps, large weight matrices. Use Heatmap up to a few hundred cells, where single values matter and can be read.',
    usage: `<PixelMap values={weights} rows={64} cols={64} diverging label="Weights of layer 2" />
<PixelMap values={image} rows={28} cols={28} kind="token" max={1} label="A handwritten 7" />`,
  };
</script>

<script lang="ts">
  import { Piece, Slider, Legend } from '@kit';
  import PixelMap from '../PixelMap.svelte';
  import { fmt } from '@core/format';

  const SIZE = 48;
  let frequency = $state(2);

  // Sinusoidal position encodings: rows are positions, columns are dimensions.
  const values = $derived(
    Float32Array.from({ length: SIZE * SIZE }, (_, k) => {
      const position = Math.floor(k / SIZE);
      const dim = k % SIZE;
      const angle = position / Math.pow(10, (frequency * Math.floor(dim / 2) * 2) / SIZE);
      return dim % 2 === 0 ? Math.sin(angle) : Math.cos(angle);
    }),
  );
</script>

<Piece
  id="kit-pixel-map"
  title="2,304 numbers as a picture"
  data="illustrative"
  width="text"
  prompt="Lower the base and watch the waves on the right speed up."
  onreset={() => (frequency = 2)}
>
  <div class="map">
    <PixelMap {values} rows={SIZE} cols={SIZE} diverging max={1} label="Position encodings" />
  </div>
  {#snippet readout()}
    <Legend
      items={[
        { kind: 'param', label: 'below zero' },
        { kind: 'grad', label: 'above zero' },
      ]}
    />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Base (power of ten)"
      bind:value={frequency}
      min={1}
      max={4}
      step={0.5}
      format={(v) => fmt(v, 1)}
    />
  {/snippet}
</Piece>

<style>
  .map {
    max-width: 20rem;
    margin-inline: auto;
  }
</style>
