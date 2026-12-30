<!--
  Six requests at the door of a remote server, and four checks that can be switched off.
  door() is tested against the answers of remote.py for every set of checks.
  Data: web/public/data/m08_agents/l10_many_tools_and_remote_servers/door.json
-->
<script lang="ts">
  import { Piece, Segmented, Toggle } from '@kit';
  import { CHECKS, door, VISITORS, type Check, type Tool } from './data';

  const allOn = (): Record<Check, boolean> => ({
    signature: true,
    expiry: true,
    audience: true,
    scope: true,
  });
  const LABELS: Record<Check, string> = {
    signature: 'Signed by our login service?',
    expiry: 'Still valid?',
    audience: 'Made for this server?',
    scope: 'May it use this tool?',
  };
  const WORDS: Record<number, string> = { 200: 'done', 401: 'who are you?', 403: 'not allowed' };

  let tool = $state<Tool>('close_ride');
  let on = $state(allOn());

  const rows = $derived(
    VISITORS.map((v) => {
      const now = door(v, tool, on);
      // Only the last visitor, and the reader when it only reads, should get in.
      return { ...v, ...now, leak: now.status === 200 && door(v, tool, allOn()).status !== 200 };
    }),
  );

  /** What a visitor meets at check number `i`: nothing once an earlier check has stopped it. */
  function mark(row: (typeof rows)[number], check: Check, i: number): string {
    if (row.stoppedBy === 'token') return '';
    if (row.stoppedBy && CHECKS.indexOf(row.stoppedBy as Check) < i) return '';
    if (!on[check]) return 'off';
    return row.stoppedBy === check ? 'no' : 'yes';
  }

  function reset() {
    tool = 'close_ride';
    on = allOn();
  }
</script>

<Piece
  id="the-door"
  title="Six requests at the door"
  data="real"
  prompt="Switch off one check at a time. Who gets in, and what could they do?"
  source="lessons/m08_agents/l10_many_tools_and_remote_servers/remote.py"
  grid={false}
  onreset={reset}
>
  <div class="door" role="table" aria-label="What the server answers to each token">
    <div class="row head" role="row">
      <span role="columnheader">the token says</span>
      {#each CHECKS as check (check)}
        <span role="columnheader" class:is-off={!on[check]}>{check}</span>
      {/each}
      <span role="columnheader">answer</span>
    </div>
    {#each rows as row (row.name)}
      <div class="row" class:is-leak={row.leak} role="row">
        <span class="says" role="rowheader">{row.says}</span>
        {#each CHECKS as check, i (check)}
          {@const m = mark(row, check, i)}
          <span class="cell {m}" role="cell">
            <em>{check}</em>{m === 'yes' ? '✓' : m === 'no' ? '✕' : m === 'off' ? 'off' : ''}
          </span>
        {/each}
        <span class="answer" role="cell">
          <b>{row.status}</b>
          {row.leak ? 'gets in' : WORDS[row.status]}
        </span>
      </div>
    {/each}
  </div>

  {#snippet controls()}
    <Segmented
      label="The request"
      options={[
        { value: 'list_status', label: 'show the rides' },
        { value: 'close_ride', label: 'close the Kraken' },
      ]}
      bind:value={tool}
    />
    <div class="checks">
      {#each CHECKS as check (check)}
        <Toggle label={LABELS[check]} bind:checked={on[check]} />
      {/each}
    </div>
  {/snippet}
</Piece>

<style>
  .door {
    display: grid;
    gap: 0.35rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .row {
    display: grid;
    grid-template-columns: minmax(0, 2.2fr) repeat(4, minmax(0, 0.8fr)) minmax(0, 1.4fr);
    gap: var(--sp-2);
    align-items: center;
    min-height: 2.6rem;
    padding: 0.2rem var(--sp-3);
    border: 1.5px solid transparent;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
  }
  .head {
    min-height: 0;
    background: none;
    font-size: var(--fs-00);
  }
  .head .is-off {
    text-decoration: line-through;
  }
  .says {
    color: var(--text);
  }
  .cell em {
    display: none;
    font-style: normal;
  }
  .cell.yes {
    color: var(--c-prob);
  }
  .cell.no {
    color: var(--c-grad);
  }
  .cell.off {
    font-size: var(--fs-00);
  }
  .answer b {
    margin-right: 0.4em;
    font-weight: 500;
    color: var(--text);
  }
  .checks {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
    width: 100%;
  }
  .is-leak {
    border-color: var(--c-grad);
  }
  .is-leak .answer {
    color: var(--text);
  }

  @media (max-width: 700px) {
    .head {
      display: none;
    }
    .row {
      grid-template-columns: 1.3fr 1fr 1.15fr 0.8fr;
      align-items: start;
      gap: 0.3rem var(--sp-2);
      padding: var(--sp-2) var(--sp-3);
    }
    .says,
    .answer {
      grid-column: 1 / -1;
    }
    .cell {
      min-height: 2.6em;
      font-size: var(--fs-00);
    }
    .cell em {
      display: block;
      color: var(--text-2);
    }
  }
</style>
