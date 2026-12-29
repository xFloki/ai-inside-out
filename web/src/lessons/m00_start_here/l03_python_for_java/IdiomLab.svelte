<!--
  IdiomLab: pick an array expression, tap an entry of its result, and see which input entries it was
  made from, next to the Java loops that do the same.

    <IdiomLab client:load group="one" />   slices, sums and rearrangements of one array
    <IdiomLab client:visible group="two" />   broadcasting, * and @

  Everything on screen comes from web/public/data/m00_start_here/l03_python_for_java/idioms.json:
  the results are NumPy's and the loops are regions of Idioms.java, which a test runs.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Select } from '@kit';
  import { loadData } from '@core/data';
  import ArrayGrid from './ArrayGrid.svelte';
  import { gridOf, workText, type Idiom } from './idioms';

  interface Props {
    group: 'one' | 'two';
  }

  let { group }: Props = $props();

  const TEXT = {
    one: {
      id: 'one-array',
      title: 'One array in, one array out',
      prompt:
        'Tap an entry of the result to see where it came from. Then change the expression to x[1] and to x.sum(axis=0).',
      start: 'column',
      headings: {
        row: 'Take a part',
        sum_axis0: 'Add up',
        transpose: 'Rearrange',
      } as Record<string, string>,
    },
    two: {
      id: 'two-arrays',
      title: 'Two arrays of different shapes',
      prompt: 'Tap entries of the result and watch which copy is used. Then choose x + c.',
      start: 'add_row',
      headings: { add_row: 'Broadcasting', times: 'Two products' } as Record<string, string>,
    },
  };
  // The group is fixed in the page, so it is read once.
  // svelte-ignore state_referenced_locally
  const text = TEXT[group];

  let idioms = $state<Idiom[]>([]);
  let name = $state(text.start);
  let entry = $state(0);

  onMount(async () => {
    const data = await loadData<Record<'one' | 'two', Idiom[]>>(
      'm00_start_here/l03_python_for_java',
      'idioms',
    );
    idioms = data[group];
  });

  const idiom = $derived(idioms.find((i) => i.name === name));
  const options = $derived.by(() => {
    let heading = '';
    return idioms.map((i) => {
      heading = text.headings[i.name] ?? heading;
      return { value: i.name, label: i.code, group: heading };
    });
  });

  // An input is stretched when the two arrays are combined entry by entry and it is the smaller one.
  function stretch(i: Idiom, which: number): number[] | undefined {
    if (!i.output || (i.how !== 'add' && i.how !== 'times')) return undefined;
    const [rows, columns] = gridOf(i.inputs[which].shape);
    const [outRows, outColumns] = gridOf(i.output.shape);
    return rows < outRows || columns < outColumns ? i.output.shape : undefined;
  }

  const OPERATOR = { pick: '', sum: '', add: '+', times: '*', matmul: '@' };

  function reset() {
    name = text.start;
    entry = 0;
  }
</script>

<Piece
  id={text.id}
  title={text.title}
  data="real"
  prompt={text.prompt}
  source="lessons/m00_start_here/l03_python_for_java/idioms.py"
  grid={false}
  onreset={reset}
>
  {#if idiom}
    <div class="lab">
      <div class="data">
        <div class="arrays">
          {#each idiom.inputs as input, which (input.name)}
            {#if which > 0}<span class="sign">{OPERATOR[idiom.how]}</span>{/if}
            <ArrayGrid
              label={input.label}
              shape={input.shape}
              values={input.values}
              lit={idiom.sources?.[entry][which]}
              stretchTo={stretch(idiom, which)}
              {entry}
            />
          {/each}
          {#if idiom.output}
            <span class="sign" class:is-arrow={idiom.inputs.length === 1}>
              {idiom.inputs.length > 1 ? '=' : '→'}
            </span>
            <ArrayGrid
              label={idiom.inputs.length > 1 ? 'result' : idiom.code}
              shape={idiom.output.shape}
              values={idiom.output.values}
              lit={[entry]}
              onpick={(position) => (entry = position)}
            />
          {/if}
        </div>
        <p class="work" aria-live="polite">
          {#if idiom.error}
            <strong>ValueError:</strong> {idiom.error}
          {:else}
            {workText(idiom, entry)}
          {/if}
        </p>
      </div>
      <div class="java">
        <p>The same in Java</p>
        <div class="code">{idiom.java}</div>
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet controls()}
    <Select
      label="Expression"
      bind:value={name}
      {options}
      width="19rem"
      onchange={() => (entry = 0)}
    />
  {/snippet}
</Piece>

<style>
  .lab {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-6);
    align-content: flex-start;
    align-items: flex-start;
    min-height: 16rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .data {
    display: grid;
    gap: var(--sp-4);
    flex: 1 1 auto;
  }
  .java {
    flex: 1 1 23rem;
    min-width: 0;
  }
  .arrays {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-4);
    min-height: 9rem;
  }
  .sign {
    color: var(--text-2);
    font-size: var(--fs-2);
  }
  .work {
    margin: 0;
    min-height: 1.5em;
    color: var(--text);
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
  }
  .java p {
    margin: 0 0 var(--sp-2);
    color: var(--text-3);
    font-family: var(--font-body);
  }
  .code {
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    line-height: 1.55;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .loading {
    display: grid;
    place-items: center;
    min-height: 16rem;
    margin: 0;
    color: var(--text-3);
  }
  @media (max-width: 40rem) {
    .sign {
      flex-basis: 100%;
      line-height: 1;
    }
    .sign.is-arrow {
      flex-basis: auto;
      margin-right: 60%;
      transform: rotate(90deg);
    }
    .data,
    .java {
      flex-basis: 100%;
    }
    .code {
      padding: var(--sp-2);
      font-size: var(--fs-00);
    }
  }
</style>
