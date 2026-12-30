<!--
  SyncPage: somebody edits one page of the handbook and the store has to follow. The learner chooses
  the edit, how the rows are named and how the page was cut, and sees which rows of the page the
  store holds afterwards and what a question finds. Every combination was run by store.py.

    <SyncPage client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    SOURCE_DIR,
    type Chunker,
    type Edit,
    type RowState,
    type Sync,
    type SyncFile,
  } from './filtered';

  const STATES: Record<RowState, string> = {
    kept: 'as it was',
    new: 'embedded now',
    stale: 'old text',
    copy: 'second copy',
  };

  let file = $state<SyncFile | null>(null);
  let failed = $state('');
  let edit = $state<Edit>('number');
  let sync = $state<Sync>('add');
  let chunker = $state<Chunker>('paragraph');

  onMount(() => {
    loadData<SyncFile>(LESSON, 'sync')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const run = $derived(
    file?.runs.find((r) => r.edit === edit && r.sync === sync && r.chunker === chunker) ?? null,
  );
  const wrong = $derived(
    run ? run.rows.filter((row) => row.state === 'stale' || row.state === 'copy').length : 0,
  );
  const place = (id: string) => (run?.found.findIndex((hit) => hit.id === id) ?? -1) + 1;

  /** The few words that tell a row apart: the dinner time if it has one, else its beginning. CSS cuts what does not fit. */
  function excerpt(text: string): [string, string, string] {
    const time = text.match(/dinner is at \d\d:\d\d/);
    if (!time || time.index === undefined) return [text, '', ''];
    return [
      `${text.split(' ').slice(0, 2).join(' ')} … `,
      time[0],
      text.slice(time.index + time[0].length),
    ];
  }

  function reset() {
    edit = 'number';
    sync = 'add';
    chunker = 'paragraph';
  }
</script>

<Piece
  id="sync-page"
  title="Edit a page, then sync the store"
  data="real"
  grid={false}
  prompt="Dinner moved from 19:00 to 19:30. Which times does the store give now? Change how rows are named."
  source={`${SOURCE_DIR}/store.py`}
  onreset={reset}
>
  {#if failed}
    <p class="note">{failed}</p>
  {:else if !file || !run}
    <p class="note">Loading the runs…</p>
  {:else}
    <p class="note">rows of the page “Kitchen and meals” in the store</p>
    {#if run.rows.length}
      <div class="rows">
        <ul>
          {#each run.rows as row (row.id)}
            {@const [start, time, end] = excerpt(row.text)}
            <li class={`is-${row.state}`}>
              <span class="text">{start}<b>{time}</b>{end}</span>
              <span class="state">{STATES[row.state]}</span>
              <span class="hit">{place(row.id) ? `result ${place(row.id)}` : ''}</span>
            </li>
          {/each}
        </ul>
      </div>
    {:else}
      <p class="empty">None. The page is gone, and so are its rows.</p>
    {/if}
    <p class="note">“result 1 to 3”: what the search returns for “{file.question}”</p>
  {/if}

  {#snippet readout()}
    {#if run}
      <Readout label="texts embedded" value={String(run.embedded)} kind="vector" />
      <Readout label="rows that should not be there" value={String(wrong)} kind="grad" />
    {/if}
    <Goal
      id="sync-page-one"
      label="Add a paragraph at the top, embed one text only, and leave no wrong row."
      met={run !== null && edit === 'insert' && run.embedded === 1 && wrong === 0}
      success="Both choices matter: paragraphs do not move the other cuts, and a name made from the text does not depend on the place."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Edit"
      bind:value={edit}
      options={[
        { value: 'number', label: 'Change a time' },
        { value: 'insert', label: 'Add at the top' },
        { value: 'cut', label: 'Cut the end' },
        { value: 'delete', label: 'Delete the page' },
      ]}
    />
    <Segmented
      label="Rows are named by"
      bind:value={sync}
      options={[
        { value: 'add', label: 'A new number' },
        { value: 'position', label: 'Page and place' },
        { value: 'content', label: 'Their text' },
      ]}
    />
    <Segmented
      label="Chunks"
      bind:value={chunker}
      options={[
        { value: 'paragraph', label: 'Paragraphs' },
        { value: 'words', label: '60 words' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .note,
  .empty {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .empty {
    padding: var(--sp-4);
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-ctl);
  }
  .rows {
    container-type: inline-size;
  }
  ul {
    display: grid;
    gap: 2px;
    margin: 0 0 var(--sp-3);
    padding: 0;
    list-style: none;
  }
  li {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 7.5rem 5rem;
    gap: var(--sp-1) var(--sp-3);
    align-items: baseline;
    margin: 0;
    padding: var(--sp-1) var(--sp-3);
    border-left: 4px solid var(--line-strong);
    background: var(--surface-sunk);
    font-size: var(--fs-00);
  }
  li.is-new {
    border-left-color: var(--c-vector);
  }
  li.is-stale,
  li.is-copy {
    border-left: 4px dashed var(--c-grad);
  }
  .text {
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .state,
  .hit {
    color: var(--text-2);
    white-space: nowrap;
  }
  .hit {
    color: var(--text);
  }
  @container (max-width: 520px) {
    li {
      grid-template-columns: 1fr auto;
    }
    .text {
      grid-column: 1 / -1;
    }
  }
</style>
