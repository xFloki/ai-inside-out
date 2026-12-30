<!--
  What a vision-language model reads and writes: 64 image tokens, the question's tokens, and then
  its answer, one token at a time. Every answer was recorded from SmolVLM-256M by the export,
  with the probability the model gave to each token it wrote.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Scene, Segmented, Step, Timeline, phase } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct, showWhitespace } from '@core/format';
  import PhotoPicker from './PhotoPicker.svelte';
  import { LESSON, type Answers, type Photos } from './data';

  const tl = new Timeline({ duration: 7.5, steps: ['The photo', 'The question', 'The answer'] });
  const SHORT = ['Describe it', 'Count the objects', 'Read the text'];

  let photos = $state.raw<Photos | null>(null);
  let recorded = $state.raw<Answers | null>(null);
  let pick = $state('cat');
  let question = $state(0);

  onMount(async () => {
    [photos, recorded] = await Promise.all([
      loadData<Photos>(LESSON, 'photos'),
      loadData<Answers>(LESSON, 'answers'),
    ]);
  });

  // The ninth choice is the cat with the sticker.
  const STICKER = 'cat with a sticker';
  const photo = $derived(pick === STICKER ? 'cat' : pick);
  const sticker = $derived(pick === STICKER ? 'rocket' : '');
  const source = (n: string, s: string) =>
    photos?.images.find((p) => p.name === n && p.sticker === s)?.src ?? '';
  const names = $derived(photos ? [...photos.names, STICKER] : []);
  const srcs = $derived(
    photos ? [...photos.names.map((n) => source(n, '')), source('cat', 'rocket')] : [],
  );
  const item = $derived(
    recorded?.answers.find(
      (a) =>
        a.photo === photo && a.sticker === sticker && a.question === recorded?.questions[question],
    ),
  );

  const at = $derived(tl.t / 2.5);
  const imageShown = $derived(Math.round(phase(at, 0.15, 0.85) * (item?.image_tokens ?? 0)));
  const textShown = $derived(Math.round(phase(at, 1.05, 1.8) * (item?.after.length ?? 0)));
  const answerShown = $derived(Math.round(phase(at, 2.05, 2.9) * (item?.answer.length ?? 0)));
  const sentence = $derived(
    item?.answer
      .slice(0, answerShown)
      .map((a) => a.text)
      .join('')
      .trim() ?? '',
  );
  const shaky = $derived(
    item?.answer
      .slice(0, answerShown)
      .reduce<{ text: string; p: number } | null>(
        (low, a) => (!low || a.p < low.p ? a : low),
        null,
      ) ?? null,
  );
</script>

<Piece
  id="ask-photo"
  title="A photo and a question, in one sequence"
  data="real"
  prompt="Ask the cat photo to “read the text”. There is no text in it."
  source="lessons/m09_generative_media/l05_vision_language/with_libraries.py"
  onreset={() => {
    pick = 'cat';
    question = 0;
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={item !== undefined} autoplay>
    <div class="layout">
      <img class="photo" src={source(photo, sticker)} alt={pick} />
      <div class="sequence" aria-label="The token sequence">
        {#each item?.before ?? [] as text, i (i)}
          <span class="chip special">{showWhitespace(text)}</span>
        {/each}
        <span class="patches" role="img" aria-label="{item?.image_tokens ?? 0} image tokens">
          {#each { length: item?.image_tokens ?? 0 } as _, i (i)}
            <i class:is-in={i < imageShown}></i>
          {/each}
        </span>
        {#each item?.after ?? [] as text, i (i)}
          <span
            class="chip {/^<.+>$/.test(text) ? 'special' : 'text'}"
            class:is-out={i >= textShown}
          >
            {showWhitespace(text)}
          </span>
        {/each}
        {#each item?.answer ?? [] as token, i (i)}
          <span class="chip answer" class:is-out={i >= answerShown}>
            {showWhitespace(token.text)}<small>{fmtPct(token.p, 0)}</small>
          </span>
        {/each}
      </div>
    </div>
    {#snippet caption()}
      <Step at={0}>
        The vision encoder reads the photo and hands over {item?.image_tokens ?? 64} vectors. They take
        up places in the sequence, like words.
      </Step>
      <Step at={1}>The question follows, cut into ordinary text tokens.</Step>
      <Step at={2}>
        The language model writes on from there, one token at a time. Under each token is how likely
        the model found it.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="SmolVLM answers" value={sentence || '…'} kind="prob" />
    <Readout
      label="least sure of"
      value={shaky ? `“${shaky.text.trim()}”,  ${fmtPct(shaky.p, 0)}` : '…'}
      kind="prob"
    />
    <Legend
      items={[
        { kind: 'vector', label: 'image tokens' },
        { kind: 'token', label: 'text tokens' },
        { kind: 'prob', label: 'answer tokens' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Question"
      bind:value={question}
      options={SHORT.map((label, value) => ({ value, label }))}
      onchange={() => tl.reset()}
    />
    {#if photos}
      <PhotoPicker {names} {srcs} bind:value={pick} />
    {/if}
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: 200px minmax(0, 1fr);
    gap: var(--sp-6);
    align-items: start;
    min-height: 17rem;
  }
  @media (max-width: 640px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
    .photo {
      width: 140px !important;
    }
  }
  .photo {
    display: block;
    width: 200px;
    aspect-ratio: 1;
    border-radius: var(--r-chip);
  }
  .sequence {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 4px;
    min-width: 0;
  }
  .chip {
    display: inline-flex;
    flex-direction: column;
    padding: 2px 6px;
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--inst-ink);
    white-space: pre;
  }
  .chip.special {
    color: var(--inst-ink-3);
    font-size: var(--fs-00);
  }
  .chip.text {
    border-color: var(--c-token);
  }
  .chip.answer {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 14%, var(--surface));
  }
  .chip small {
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
  }
  .chip.is-out {
    visibility: hidden;
  }
  .patches {
    display: grid;
    grid-template-columns: repeat(16, 14px);
    gap: 2px;
    padding: 4px;
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
  }
  .patches i {
    aspect-ratio: 1;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-vector) 10%, var(--surface));
  }
  .patches i.is-in {
    background: color-mix(in oklab, var(--c-vector) 65%, var(--surface));
  }
</style>
