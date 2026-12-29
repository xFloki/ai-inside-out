<!--
  PageReader: a page of a real PDF on the left, as words with positions, and the text you get out
  of it on the right. A line drawn over the page shows the order in which it is read. The learner
  chooses the order and the repairs, and sees the sentences that answer four questions break apart
  or come back together. The words come from pages.json; the repairs run here, in reading.ts.

    <PageReader client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Goal, Piece, Readout, Scene, Segmented, Timeline, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    findQuote,
    quoteWords,
    read,
    segments,
    toWords,
    type Order,
    type PagesFile,
  } from './reading';

  type PageId = 'columns' | 'table';

  let file = $state<PagesFile | null>(null);
  let failed = $state('');
  let pageId = $state<PageId>('columns');
  let order = $state<Order>('across');
  let furniture = $state(false);
  let join = $state(false);
  let headings = $state(false);
  let questionId = $state('q28');
  let hovered = $state<number | null>(null);

  const tl = new Timeline({ duration: 8 });
  const frame = new ElementSize(1060, 0);
  const wide = $derived(frame.width >= 760);

  onMount(() => {
    tl.seek(tl.duration); // at rest the whole page has been read; Play reads it again
    loadData<PagesFile>(LESSON, 'pages')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const page = $derived(file?.pages.find((p) => p.id === pageId) ?? null);
  const words = $derived(page ? toWords(page.words) : []);
  const blocks = $derived(words.length ? read(words, { order, furniture, join, headings }) : []);
  /** Which printed line belongs to which block, in the order they are read. */
  const stops = $derived(
    blocks.flatMap((block, i) => block.from.map((line) => ({ line, block: i }))),
  );
  const reached = $derived(Math.ceil(tl.progress * stops.length - 1e-9));
  const current = $derived(tl.atEnd ? null : (stops[reached - 1] ?? null));
  const readBlocks = $derived(tl.atEnd ? blocks.length : (current?.block ?? -1) + 1);

  const question = $derived(
    pageId === 'columns' ? (file?.questions.find((q) => q.id === questionId) ?? null) : null,
  );
  const marked = $derived(question ? quoteWords(words, question.evidence) : new Set<never>());
  const states = $derived(
    file && pageId === 'columns'
      ? file.questions.map((q) => ({ ...q, whole: findQuote(blocks, q.evidence) !== null }))
      : [],
  );
  const whole = $derived(states.filter((q) => q.whole).length);
  const isWhole = $derived(states.find((q) => q.id === questionId)?.whole ?? false);

  // The lower part of both pages is empty: leave it out and bring the footer up.
  const bottom = $derived(Math.max(0, ...words.filter((w) => !w.furniture).map((w) => w.y)) + 22);
  const FOOTER = 22;
  const top = (y: number) => (y > bottom ? bottom + FOOTER : y);

  // A band behind each line that has been read. Going down to the next line is ordinary reading;
  // a thin line shows the other moves: to another column, another cell, or back up the page.
  const seen = $derived(stops.slice(0, reached).map((stop) => stop.line));
  const jumps = $derived(
    seen
      .slice(1)
      .map((to, i) => ({ from: seen[i], to }))
      .filter(({ from, to }) => to.y <= from.y || Math.abs(to.x - from.x) > 12)
      .map(({ from, to }) => `M${from.right} ${top(from.y) - 3}L${to.x} ${top(to.y) - 3}`)
      .join(''),
  );

  // The sheet can be shorter than its text: keep in view, inside it only, the
  // line that is being read, or the sentence to follow once the page is done.
  let sheet = $state<HTMLElement>();
  $effect(() => {
    if (!sheet || !blocks.length) return;
    const mark = tl.atEnd ? sheet.querySelector('mark') : sheet.children[readBlocks - 1];
    const y = mark
      ? mark.getBoundingClientRect().top - sheet.getBoundingClientRect().top + sheet.scrollTop
      : 0;
    const visible = y >= sheet.scrollTop && y < sheet.scrollTop + sheet.clientHeight - 60;
    if (questionId && !visible) sheet.scrollTop = Math.max(0, y - 60);
  });

  const ORDERS: Record<PageId, { value: Order; label: string }[]> = {
    columns: [
      { value: 'across', label: 'Straight across' },
      { value: 'columns', label: 'Column by column' },
    ],
    table: [
      { value: 'across', label: 'Straight across' },
      { value: 'columns', label: 'Column by column' },
      { value: 'rows', label: 'Row by row' },
    ],
  };

  function choosePage(id: PageId) {
    pageId = id;
    order = 'across';
    hovered = null;
    tl.pause();
    tl.seek(tl.duration);
  }

  function reset() {
    choosePage('columns');
    furniture = join = headings = false;
    questionId = 'q28';
  }
</script>

<Piece
  id="page-reader"
  title="One page, read in different orders"
  data="real"
  grid={false}
  prompt={pageId === 'columns'
    ? 'All four answers on this page are in pieces. Change the order, then add repairs, until each one is whole.'
    : 'Read the table in all three orders. Which one keeps E-520 next to what to do about it?'}
  source="lessons/m07_rag/l02_text_from_files/repair.py"
  onreset={reset}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !file || !page}
        <p class="status">Loading the page…</p>
      {:else}
        <div class="wrap" use:frame.observe>
          {#if pageId === 'columns'}
            <div class="questions" role="radiogroup" aria-label="Question to follow">
              {#each states as item (item.id)}
                <button
                  type="button"
                  role="radio"
                  class="question"
                  class:is-on={item.id === questionId}
                  aria-checked={item.id === questionId}
                  onclick={() => (questionId = item.id)}
                >
                  <span class="question-text">{item.question}</span>
                  <span class="pill" class:is-broken={!item.whole}>
                    {item.whole ? 'whole' : 'in pieces'}
                  </span>
                </button>
              {/each}
            </div>
          {/if}
          <div class="layout" class:is-wide={wide}>
            <figure>
              <figcaption>the page, and the path of the reader</figcaption>
              <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
              <div class="paper" tabindex="0" role="region" aria-label="The page">
                <svg
                  viewBox={`16 12 ${file.width - 32} ${bottom + FOOTER - 4}`}
                  role="img"
                  aria-label={`Page ${page.number} of the PDF, ${page.title}, with a line that shows the order in which its lines are read`}
                >
                  {#each seen as line, i (i)}
                    <rect
                      class="band"
                      x={line.x - 1}
                      y={top(line.y) - 7}
                      width={line.right - line.x + 2}
                      height="9"
                      rx="1.5"
                    />
                  {/each}
                  <path class="path" d={jumps} />
                  {#each words as word, i (i)}
                    <text
                      class="word"
                      class:is-out={furniture && word.furniture}
                      class:is-evidence={marked.has(word as never)}
                      class:is-hovered={hovered !== null &&
                        blocks[hovered]?.from.some((line) => line.words.includes(word))}
                      x={word.x}
                      y={top(word.y)}
                      font-size={word.size}
                      font-weight={word.size > 9.5 ? 700 : 400}
                      textLength={Math.max(0.5, word.right - word.x)}
                      lengthAdjust="spacingAndGlyphs"
                    >
                      {word.text}
                    </text>
                  {/each}
                  {#if current}
                    <circle
                      class="head"
                      cx={current.line.right}
                      cy={top(current.line.y) - 3}
                      r="4"
                    />
                  {/if}
                </svg>
              </div>
            </figure>
            <section aria-label="The text that comes out">
              <p class="col-head">the text that comes out</p>
              <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
              <div
                class="sheet"
                bind:this={sheet}
                tabindex="0"
                role="region"
                aria-label="Extracted text"
              >
                {#each blocks as block, i (i)}
                  <!-- svelte-ignore a11y_no_static_element_interactions -->
                  <p
                    class:is-later={i >= readBlocks}
                    class:is-joined={block.from.length > 1}
                    onpointerenter={() => (hovered = i)}
                    onpointerleave={() => (hovered = null)}
                  >
                    {#each segments(block, marked) as part, j (j)}{#if part.on}<mark
                          class:is-broken={!isWhole}
                        >
                          {part.text}
                        </mark>{:else}{part.text}{/if}{/each}
                  </p>
                {/each}
              </div>
            </section>
          </div>
        </div>
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if pageId === 'columns'}
      <Readout
        label="answers whole"
        value={`${whole} of ${file?.questions.length ?? 4}`}
        kind="attention"
      />
    {/if}
    <Readout label="pieces of text" value={String(blocks.length)} kind="token" />
    {#if pageId === 'columns'}
      <Goal
        id="page-reader-whole"
        label="Get all four answers whole."
        met={whole === 4}
        progress={whole / 4}
        success="Two repairs are enough here: read by column, then join the lines. The other two clean up what is left."
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Page"
      bind:value={() => pageId, choosePage}
      options={[
        { value: 'columns', label: 'Two columns' },
        { value: 'table', label: 'A table' },
      ]}
    />
    <Segmented label="Read" bind:value={order} options={ORDERS[pageId]} />
    <Toggle label="Drop header, footer" bind:checked={furniture} />
    <Toggle label="Join lines" bind:checked={join} disabled={order === 'rows'} />
    <Toggle label="Mark headings" bind:checked={headings} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .questions {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
    gap: var(--sp-1) var(--sp-2);
    margin-bottom: var(--sp-4);
  }
  .question {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text-2);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .question:hover,
  .question.is-on {
    border-color: var(--line-strong);
  }
  .question.is-on {
    background: var(--surface-raised);
    color: var(--text);
  }
  .question:focus-visible,
  .paper:focus-visible,
  .sheet:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .question-text {
    min-width: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
  }
  .pill {
    flex: none;
    padding: 0 0.5em;
    border: 1px solid var(--c-attention);
    border-radius: var(--r-chip);
    color: var(--text);
    font-size: var(--fs-00);
    white-space: nowrap;
  }
  .pill.is-broken {
    border-color: var(--c-grad);
    border-style: dashed;
  }

  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4);
  }
  .layout.is-wide {
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  }
  /* Beside the page, the text is as tall as the page. */
  .is-wide section {
    display: flex;
    flex-direction: column;
  }
  .is-wide .sheet {
    flex: 1 1 21rem;
    height: 0;
  }
  figure {
    margin: 0;
  }
  figcaption,
  .col-head {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  /* On a phone the page keeps a readable size and moves sideways under the finger. */
  .paper {
    overflow-x: auto;
    scrollbar-width: thin;
    scrollbar-color: var(--line-strong) transparent;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
  }
  svg {
    display: block;
    width: 100%;
    min-width: 32rem;
    height: auto;
  }
  .word {
    font-family: var(--font-body);
    fill: var(--text);
  }
  .word.is-out {
    opacity: 0.3;
  }
  .word.is-evidence {
    font-weight: 700;
    text-decoration: underline;
    text-decoration-color: var(--c-attention);
  }
  .word.is-hovered {
    fill: var(--c-token);
  }
  .band {
    fill: var(--c-attention);
    opacity: 0.22;
  }
  .path {
    fill: none;
    stroke: var(--c-attention);
    stroke-width: 1;
    opacity: 0.55;
  }
  .head {
    fill: var(--c-attention);
  }
  .sheet {
    height: 21rem;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: var(--line-strong) transparent;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
  }
  .sheet p {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.55;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .sheet p.is-joined {
    margin-bottom: var(--sp-2);
  }
  .sheet p.is-later {
    opacity: 0.25;
  }
  mark {
    background: none;
    color: inherit;
    font-weight: 600;
    text-decoration: underline solid var(--c-attention) 3px;
    text-underline-offset: 0.2em;
  }
  mark.is-broken {
    text-decoration: underline dashed var(--c-grad) 3px;
  }
</style>
