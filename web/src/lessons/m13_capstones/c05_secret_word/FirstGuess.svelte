<!--
  What the unlit names before it has heard a single clue: the word the model picks most often
  in each topic, and what happens to it when the words are listed in another order. Data: stats.json, first_guess (first_guess.py).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';

  interface Topic {
    topic: string;
    samples: number;
    guesses: Record<string, number>;
    shuffled: Record<string, number>;
  }
  let topics = $state.raw<Topic[]>([]);
  let order = $state<'guesses' | 'shuffled'>('guesses');
  let picked = $state<number | null>(null);
  onMount(async () => {
    topics = (
      await loadData<{ first_guess: { topics: Topic[] } }>('m13_capstones/c05_secret_word', 'stats')
    ).first_guess.topics;
  });
  const ranked = (topic: Topic, from: 'guesses' | 'shuffled') =>
    Object.entries(topic[from]).sort((a, b) => b[1] - a[1]);
  const bars = $derived(
    topics.map((topic) => {
      const [word] = ranked(topic, 'guesses')[0];
      return { label: word, value: (topic[order][word] ?? 0) / topic.samples };
    }),
  );
  const shown = $derived(topics[picked ?? 0]);
</script>

<Piece
  id="unlit-first-guess"
  title="Guesses made before any clue"
  data="real"
  prompt="Shuffle the list and see which guesses survive. Pick a word to see its topic."
  source="lessons/m13_capstones/c05_secret_word/first_guess.py"
  width="text"
  grid={false}
  onreset={() => {
    picked = null;
    order = 'guesses';
  }}
>
  {#if shown}
    <BarList
      label="How often the model gives its most common first guess of each topic"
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
        value={ranked(shown, order)
          .map(([word, count]) => `${word} ${count}`)
          .join(', ')}
        kind="prob"
      />
    {/if}
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="The eight words are listed"
      options={[
        { value: 'guesses', label: 'as in the game' },
        { value: 'shuffled', label: 'shuffled every time' },
      ]}
      bind:value={order}
    />
  {/snippet}
</Piece>
