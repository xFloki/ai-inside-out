<!--
  The same question to two models, each with and without the chat format: four real greedy
  outputs from base_vs_chat.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, Legend } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type BaseVsChat } from '@lessons/m05_llms/l03_base_to_chat/stream';

  let data = $state<BaseVsChat | null>(null);
  let model = $state<'base' | 'chat'>('base');
  let input = $state<'raw' | 'template'>('raw');

  onMount(async () => {
    data = await loadData<BaseVsChat>(LESSON, 'base_vs_chat');
  });

  const run = $derived(data?.runs.find((r) => r.model === model && r.input === input));
  const verdict = $derived(
    {
      'base/raw':
        'The base model continues the text. The answer is in there, and then it goes on and asks the question again.',
      'base/template':
        'The base model was never trained on this format, so the markers mean nothing to it.',
      'chat/raw':
        'Without the markers the chat model does not see a question addressed to it. Its first token ends the turn.',
      'chat/template': 'The format it was tuned on: one answer, then the token that ends the turn.',
    }[`${model}/${input}`],
  );
</script>

<Piece
  id="base-vs-chat"
  title="Two models, one question, with and without the format"
  data="real"
  prompt="Try all four combinations. Only one of them behaves like an assistant."
  source="lessons/m05_llms/l03_base_to_chat/with_transformers.py"
  width="text"
  grid={false}
  onreset={() => {
    model = 'base';
    input = 'raw';
  }}
>
  <div class="text" aria-live="polite">
    {#if run}
      <span class="prompt">{run.prompt}</span><span class="output">{run.output}</span>
    {:else}
      Loading…
    {/if}
  </div>
  <p class="verdict">{verdict}</p>

  {#snippet readout()}
    <Readout label="model" value={model === 'base' ? 'SmolLM2-135M' : 'SmolLM2-135M-Instruct'} />
    <Readout
      label="stopped by itself"
      value={run?.stopped ? 'yes' : `no, cut at ${data?.max_new_tokens ?? 40} tokens`}
    />
    <Legend
      items={[
        { kind: 'neutral', label: 'input' },
        { kind: 'prob', label: 'written by the model' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Model"
      bind:value={model}
      options={[
        { value: 'base', label: 'base' },
        { value: 'chat', label: 'chat' },
      ]}
    />
    <Segmented
      label="Input"
      bind:value={input}
      options={[
        { value: 'raw', label: 'plain text' },
        { value: 'template', label: 'chat format' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .text {
    height: 19rem;
    overflow-y: auto;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.5;
    white-space: pre-wrap;
    font-variant-ligatures: none;
    overflow-wrap: anywhere;
  }
  .prompt {
    color: var(--text-2);
  }
  .output {
    color: var(--text);
    background: color-mix(in oklab, var(--c-prob) 22%, transparent);
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    min-height: 3em;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
</style>
