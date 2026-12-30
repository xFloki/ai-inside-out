<!--
  A hundred tools as tiles, and which of them a real model picked for a request, with 10, 50 or 100
  of them in its prompt or with a search. Every pick is recorded.
  Data: web/public/data/m08_agents/l10_many_tools_and_remote_servers/tools.json
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, summary, visible, type Setup, type ToolsData } from './data';

  interface Props {
    /** The request the piece opens on. */
    start?: number;
  }
  let { start = 0 }: Props = $props();

  let data = $state<ToolsData | null>(null);
  let setup = $state<Setup>('search');
  // svelte-ignore state_referenced_locally
  let selected = $state(start);

  onMount(async () => {
    data = await loadData<ToolsData>(LESSON, 'tools');
  });

  const request = $derived(data?.requests[selected] ?? null);
  const run = $derived(data?.runs[setup][selected] ?? null);
  const seen = $derived(data ? visible(data, setup, selected) : new Set<string>());
  const total = $derived(data ? summary(data, setup) : { right: 0, tokens: 0 });
  const searches = $derived(run?.steps.filter((s) => s.query !== null) ?? []);
  const describe = (name: string | null) =>
    Object.values(data?.servers ?? {})
      .flat()
      .find((t) => t.name === name)?.description ?? '';

  function move(event: KeyboardEvent, index: number) {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 10, ArrowUp: -10 }[event.key];
    if (!step || !data) return;
    event.preventDefault();
    selected = Math.min(data.requests.length - 1, Math.max(0, index + step));
    const cells = (event.currentTarget as HTMLElement).closest('.requests')!;
    (cells.querySelectorAll('button')[selected] as HTMLElement | undefined)?.focus();
  }

  function reset() {
    setup = 'search';
    selected = start;
  }
</script>

<Piece
  id="tool-hunt"
  title="Forty requests, a hundred tools"
  data="real"
  prompt="Pick a red request and see what the search found. Then give the model all 100 tools, or a better search."
  source="lessons/m08_agents/l10_many_tools_and_remote_servers/evaluate.py"
  grid={false}
  onreset={reset}
>
  <div class="bench">
    <section class="col" aria-label="The requests">
      <div class="requests">
        {#each data?.requests ?? [] as r, i (r.text)}
          {@const right = data!.runs[setup][i].right}
          <button
            type="button"
            class:right
            class:wrong={!right}
            class:is-selected={i === selected}
            tabindex={i === selected ? 0 : -1}
            aria-pressed={i === selected}
            aria-label={`${r.text} ${right ? 'right tool' : 'wrong tool'}`}
            onclick={() => (selected = i)}
            onkeydown={(event) => move(event, i)}
          >
            {right ? '✓' : '✕'}
          </button>
        {/each}
      </div>
      {#if request && run}
        <div class="story" aria-live="polite">
          <p class="ask">“{request.text}”</p>
          {#each searches as s, i (i)}
            <p class="line"><span>searches</span><b>{s.query}</b></p>
          {:else}
            {#if setup !== '100'}<p class="line"><span>searches</span><b>nothing</b></p>{/if}
          {/each}
          <p class="line">
            <span>calls</span><b class:is-wrong={!run.right}>{run.picked ?? 'no tool'}</b>
            <small>{describe(run.picked)}</small>
          </p>
          {#if !run.right}
            <p class="line">
              <span>needed</span><b>{request.wanted}</b>
              <small>{describe(request.wanted)}</small>
            </p>
          {/if}
        </div>
      {/if}
      <Segmented
        label="What the model gets"
        options={[
          { value: '100', label: 'all 100' },
          { value: 'search', label: 'a search' },
          { value: 'better search', label: 'better search' },
        ]}
        bind:value={setup}
      />
      <div class="numbers">
        <Readout label="right tool" value={`${total.right} of 40`} kind="prob" large />
        <Readout label="tokens a request" value={total.tokens.toLocaleString('en-US')} large />
      </div>
    </section>

    <section class="wall" aria-label="The tools">
      <ul class="key">
        <li><i class="is-seen"></i>the model sees it</li>
        <li><i class="is-picked"></i>called, right</li>
        <li><i class="is-picked is-wrong"></i>called, wrong</li>
        <li><i class="is-needed"></i>needed</li>
      </ul>
      <div class="shelf">
        {#each Object.entries(data?.servers ?? {}) as [server, tools] (server)}
          <div
            class="server"
            class:is-idle={!tools.some((t) => seen.has(t.name) || t.name === request?.wanted)}
          >
            <h4>{server}</h4>
            <ul>
              {#each tools as t (t.name)}
                <li
                  class:is-seen={seen.has(t.name)}
                  class:is-picked={run?.picked === t.name}
                  class:is-wrong={run?.picked === t.name && !run.right}
                  class:is-needed={request?.wanted === t.name}
                  title={t.description}
                >
                  {t.name.slice(server.length + 1).replaceAll('_', ' ')}
                </li>
              {/each}
            </ul>
          </div>
        {/each}
      </div>
    </section>
  </div>
</Piece>

<style>
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.55fr);
    gap: var(--sp-5);
  }
  .col {
    display: grid;
    align-content: start;
    gap: var(--sp-4);
    min-width: 0;
  }
  .requests {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1fr));
    gap: 0.25rem;
  }
  .requests button {
    height: 1.9rem;
    padding: 0;
    border: 0;
    border-radius: 4px;
    font-size: var(--fs-00);
    color: var(--text);
    cursor: pointer;
  }
  .requests .right {
    background: color-mix(in oklab, var(--c-prob) 40%, var(--surface));
  }
  .requests .wrong {
    background: color-mix(in oklab, var(--c-grad) 60%, var(--surface));
  }
  .requests .is-selected {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .requests button:focus-visible {
    outline: 3px solid var(--text);
    outline-offset: 1px;
  }
  .story {
    display: grid;
    align-content: start;
    gap: var(--sp-2);
    min-height: 15rem;
  }
  .story p {
    margin: 0;
  }
  .ask {
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
  }
  .line {
    display: grid;
    grid-template-columns: 5rem minmax(0, 1fr);
    gap: 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .line b {
    font-weight: 500;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .line b.is-wrong::after {
    content: ' ✕';
    color: var(--c-grad);
  }
  .line small {
    grid-column: 2;
    font-size: inherit;
  }
  .numbers {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
  }
  .shelf {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: var(--sp-4) var(--sp-3);
    align-content: start;
    min-width: 0;
  }
  h4 {
    margin: 0 0 0.3rem;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 500;
    letter-spacing: 0;
    color: var(--text-2);
  }
  .wall {
    display: grid;
    align-content: start;
    gap: var(--sp-4);
    min-width: 0;
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: 0.3rem var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
  }
  .key i {
    width: 1rem;
    height: 0.8rem;
    border: 1px solid transparent;
    border-radius: 3px;
  }
  .server ul {
    display: grid;
    gap: 0.15rem;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .server li {
    margin: 0;
    padding: 0.12rem 0.35rem;
    border: 1px solid transparent;
    border-radius: 3px;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    line-height: 1.35;
    color: var(--text-3);
  }
  .server li.is-seen,
  .server li.is-needed {
    color: var(--text);
  }
  .is-seen {
    background: color-mix(in oklab, var(--c-tool) 28%, var(--surface));
  }
  .wall .is-needed {
    border-color: var(--c-prob);
  }
  .wall .is-picked {
    background: var(--c-prob);
  }
  .server li.is-picked {
    color: var(--surface);
  }
  .wall .is-wrong {
    background: var(--c-grad);
  }

  @media (max-width: 860px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
    .story {
      min-height: 13rem;
    }
  }
  @media (max-width: 560px) {
    .shelf {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .server.is-idle {
      display: none;
    }
  }
</style>
