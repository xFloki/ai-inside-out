<!--
  ChatWait: six turns of a recorded chat. For each turn, how many tokens the model reads before it
  can answer, and how long that takes, with the cache kept between turns or thrown away.

  Data: chat.json, recorded once by lessons/m04_transformer/l07_kv_cache/chat.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Scene, Timeline, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON } from './survive';

  interface Turn {
    question: string;
    tokens: number;
    new_tokens: number;
    read_all_s: number;
    read_new_s: number;
    step_s: number;
    cache_bytes: number;
  }
  const N_TURNS = 6;
  let turns = $state.raw<Turn[]>([]);
  let keep = $state(true);
  const tl = new Timeline({ duration: 9, steps: N_TURNS });

  onMount(async () => {
    turns = (await loadData<{ turns: Turn[] }>(LESSON, 'chat')).turns;
  });

  const now = $derived(turns[tl.step]);
  const longest = $derived(Math.max(1, ...turns.map((turn) => turn.tokens)));
  /** Nothing is cached before the first question: both ways do the same work there. */
  const wait = (turn: Turn) =>
    keep || turn.new_tokens === turn.tokens ? turn.read_new_s : turn.read_all_s;
  const read = (turn: Turn) => (keep ? turn.new_tokens : turn.tokens);
</script>

<Piece
  id="chat-wait"
  title="Six questions about the same rules"
  data="real"
  prompt="Step through the chat. Then stop keeping the cache and look at the wait again."
  source="lessons/m04_transformer/l07_kv_cache/chat.py"
  onreset={() => {
    tl.reset();
    keep = true;
  }}
  grid={false}
>
  <Scene timeline={tl} ready={turns.length > 0}>
    {#snippet children()}
      <ol class="turns">
        {#each turns as turn, i (turn.question)}
          <li class:is-now={i === tl.step} class:is-later={i > tl.step}>
            <span class="question">{i === 0 ? 'The rules, and: ' : ''}{turn.question}</span>
            <span class="bar">
              <span class="old" style:width={`${((turn.tokens - read(turn)) / longest) * 100}%`}
              ></span>
              <span class="new" style:width={`${(read(turn) / longest) * 100}%`}></span>
            </span>
            <span class="count">reads {read(turn)}<br />kept {turn.tokens - read(turn)}</span>
          </li>
        {/each}
      </ol>
      <Legend
        items={[
          { kind: 'token', label: 'tokens read in this turn' },
          { kind: 'vector', label: 'tokens kept in the cache' },
        ]}
      />
    {/snippet}
    {#snippet position()}
      question {tl.step + 1}/{N_TURNS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label="wait for the first token"
      value={now ? `${fmt(wait(now), 2)} s` : '–'}
      kind="token"
    />
    <Readout label="each token after it" value={now ? `${fmt(now.step_s, 2)} s` : '–'} />
    <Readout
      label="size of the cache"
      value={now ? `${Math.round(now.cache_bytes / 1e6)} MB` : '–'}
      hint="after the answer"
      kind="vector"
    />
  {/snippet}

  {#snippet controls()}
    <Toggle label="Keep the cache between questions" bind:checked={keep} />
  {/snippet}
</Piece>

<style>
  .turns {
    display: grid;
    gap: var(--sp-3);
    margin: 0 0 var(--sp-4);
    padding: 0;
    list-style: none;
  }
  li {
    display: grid;
    grid-template-columns: minmax(0, 19rem) minmax(0, 1fr) 6rem;
    gap: var(--sp-1) var(--sp-4);
    align-items: center;
    color: var(--text-2);
    font-size: var(--fs-0);
  }
  li.is-now {
    color: var(--text);
  }
  li.is-later .count,
  li.is-later .bar > span {
    visibility: hidden;
  }
  .bar {
    display: flex;
    height: 0.9rem;
    background: var(--surface-sunk);
    border-radius: 2px;
  }
  .new {
    min-width: 3px;
    background: var(--c-token);
    border-radius: 2px;
  }
  .old {
    background: var(--c-vector);
    opacity: 0.8;
    border-radius: 2px;
  }
  .question {
    font-family: var(--font-body);
  }
  .count {
    font-family: var(--font-mono);
    text-align: right;
  }
  @media (max-width: 40rem) {
    li {
      grid-template-columns: minmax(0, 1fr) 5.5rem;
    }
    .question {
      grid-column: 1 / -1;
    }
  }
</style>
