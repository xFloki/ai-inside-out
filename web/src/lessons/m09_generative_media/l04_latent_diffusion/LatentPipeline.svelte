<!--
  The two stages of a latent diffusion model as a flow, with the sizes of the original
  Stable Diffusion. Hand-drawn from the numbers in its paper: illustrative.
-->
<script lang="ts">
  import { Piece, FlowDiagram, Scene, Timeline } from '@kit';
  import type { FlowEdge, FlowMessage, FlowNode } from '@kit';

  const nodes: FlowNode[] = [
    {
      id: 'prompt',
      label: 'Prompt',
      sub: '“a red fox”',
      kind: 'token',
      shape: 'pill',
      x: 0,
      y: 0,
      cx: 0,
      cy: 0,
    },
    {
      id: 'text',
      label: 'Text encoder',
      sub: 'words to vectors',
      kind: 'vector',
      x: 1,
      y: 0,
      cx: 0,
      cy: 1,
    },
    {
      id: 'noise',
      label: 'Noise',
      sub: '64 × 64 × 4',
      shape: 'pill',
      kind: 'neutral',
      x: 1,
      y: 1.2,
      cx: 1,
      cy: 1,
    },
    {
      id: 'net',
      label: 'Denoiser',
      sub: 'runs 20 to 50 times',
      kind: 'vector',
      x: 2.2,
      y: 0.6,
      cx: 0.5,
      cy: 2.2,
    },
    {
      id: 'decoder',
      label: 'VAE decoder',
      sub: 'runs once',
      kind: 'prob',
      x: 3.4,
      y: 0.6,
      cx: 0.5,
      cy: 3.3,
    },
    {
      id: 'image',
      label: 'Image',
      sub: '512 × 512 × 3',
      kind: 'prob',
      shape: 'pill',
      x: 4.4,
      y: 0.6,
      cx: 0.5,
      cy: 4.3,
    },
  ];
  const edges: FlowEdge[] = [
    { from: 'prompt', to: 'text' },
    { from: 'text', to: 'net', label: 'condition' },
    { from: 'noise', to: 'net' },
    { from: 'net', to: 'net', label: 'repeat' },
    { from: 'net', to: 'decoder', label: 'latent' },
    { from: 'decoder', to: 'image' },
  ];
  const messages: FlowMessage[] = [
    { edge: ['prompt', 'text'], at: 0.2, duration: 0.8, label: 'text', kind: 'token' },
    { edge: ['text', 'net'], at: 1.2, duration: 0.9, label: 'vectors', kind: 'vector' },
    { edge: ['noise', 'net'], at: 1.2, duration: 0.9, label: 'noise' },
    { edge: 3, at: 2.4, duration: 0.8, label: 'step 1' },
    { edge: 3, at: 3.3, duration: 0.8, label: 'step 2' },
    { edge: 3, at: 4.2, duration: 0.8, label: 'step 3 …' },
    { edge: ['net', 'decoder'], at: 5.3, duration: 0.8, label: '16,384 numbers', kind: 'vector' },
    { edge: ['decoder', 'image'], at: 6.6, duration: 0.8, label: '786,432', kind: 'prob' },
  ];
  const tl = new Timeline({ duration: 8 });
  const stages: [number, string][] = [
    [1, 'prompt'],
    [2.1, 'text'],
    [5.3, 'net'],
    [6.6, 'decoder'],
    [Infinity, 'image'],
  ];
  const active = $derived([stages.find(([until]) => tl.t < until)![1]]);
</script>

<Piece
  id="latent-pipeline"
  title="From a prompt to a picture"
  data="illustrative"
  prompt="Press play and count how often each network runs."
  source="lessons/m09_generative_media/l04_latent_diffusion/latent_diffusion.py"
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} autoplay>
    {#snippet children()}
      <FlowDiagram
        label="A prompt goes through a text encoder into the denoiser, which starts from noise and runs many times on a small latent. The VAE decoder then turns the latent into an image once."
        {nodes}
        {edges}
        {messages}
        {active}
        t={tl.t}
      />
    {/snippet}
    {#snippet caption()}
      {#if tl.t < 2.1}
        The prompt becomes vectors, and the latent starts as pure noise.
      {:else if tl.t < 5.3}
        The big network cleans the latent a little at a time, reading the prompt at every step.
      {:else}
        The decoder runs once and turns 16,384 numbers into 786,432.
      {/if}
    {/snippet}
  </Scene>
</Piece>
