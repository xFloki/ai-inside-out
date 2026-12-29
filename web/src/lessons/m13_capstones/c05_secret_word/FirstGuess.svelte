<!--
  What the unlit names before it has heard a single clue: the model's favorite word of each
  topic, and how often it picks it. Data: stats.json, first_guess (first_guess.py).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';

  interface Topic {
    topic: string;
    samples: number;
    guesses: Record<string, number>;
  }
  let topics = $state.raw<Topic[]>([]);
  let picked = $state<number | null>(null);
  onMount(async () => {
    topics = (
      await loadData<{ first_guess: { topics: Topic[] } }>('m13_capstones/c05_secret_word', 'stats')
    ).first_guess.topics;
  });
  const ranked = (topic: Topic) => Object.entries(topic.guesses).sort((a, b) => b[1] - a[1]);
  const bars = $derived(
    topics.map((topic) => {
      const [word, count] = ranked(topic)[0];
      return { label: word, value: count / topic.samples };
    }),
  );
  const shown = $derived(topics[picked ?? 0]);
</script>

<Piece
  id="unlit-first-guess"
  title="Guesses made before any clue"
  data="real"
  prompt="Pick a word to see its topic and what else the model said."
  source="lessons/m13_capstones/c05_secret_word/first_guess.py"
  width="text"
  grid={false}
  onreset={() => (picked = null)}
>
  {#if shown}
    <BarList
      label="The unlit’s most common first guess in each topic, and how often it was given"
      items={bars}
      kind="prob"
      max={1}
      format={(value) => fmtPct(value, 0)}
      bind:selected={picked}
    />
  {/if}
  {#snippet readout()}
    {#if shown}
      <Readout label="topic" value={shown.topic} />
      <Readout
        label="{shown.samples} answers"
        value={ranked(shown)
          .map(([word, count]) => `${word} ${count}`)
          .join(', ')}
        kind="prob"
      />
    {/if}
  {/snippet}
</Piece>
