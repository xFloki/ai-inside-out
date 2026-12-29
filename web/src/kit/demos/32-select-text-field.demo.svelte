<script module lang="ts">
  export const meta = {
    name: 'Select and TextField',
    group: 'Controls',
    summary:
      'Select picks one of many options, with optional groups; keep Segmented for up to five short ones. TextField takes a line of text, or several with `rows`, and shows a counter near `maxlength`.',
    usage: `<Select label="Question" bind:value={id}
        options={questions.map((q) => ({ value: q.id, label: q.text, group: q.group }))} />
<TextField label="Your query" bind:value={query} maxlength={80} onsubmit={search} />
<TextField label="Text" bind:value={text} rows={4} />`,
  };
</script>

<script lang="ts">
  import { Piece, Readout } from '@kit';
  import Select from '../Select.svelte';
  import TextField from '../TextField.svelte';

  const splitters = {
    words: (t: string) => t.trim().split(/\s+/).filter(Boolean).length,
    letters: (t: string) => [...t].length,
    bytes: (t: string) => new TextEncoder().encode(t).length,
  };
  const START = { text: 'naïve café', unit: 'letters' as keyof typeof splitters };

  let text = $state(START.text);
  let unit = $state(START.unit);
  const count = $derived(splitters[unit](text));
</script>

<Piece
  id="kit-select-text-field"
  title="How long is a text?"
  data="illustrative"
  width="text"
  grid={false}
  prompt="Type an accent or an emoji, then compare characters with bytes."
  onreset={() => ({ text, unit } = START)}
>
  <Readout
    label="length"
    value={String(count)}
    hint={unit === 'letters' ? 'characters' : unit}
    kind="token"
    large
  />
  {#snippet controls()}
    <TextField label="Text" bind:value={text} maxlength={60} width="18rem" />
    <Select
      label="Count"
      bind:value={unit}
      width="12rem"
      options={[
        { value: 'words', label: 'words', group: 'What people count' },
        { value: 'letters', label: 'characters', group: 'What people count' },
        { value: 'bytes', label: 'bytes', group: 'What the model counts' },
      ]}
    />
  {/snippet}
</Piece>
