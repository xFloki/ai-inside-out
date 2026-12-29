<!--
  Six cases and four checks for two versions of a prompt. Pick a reply, read it, and say
  for each failure whether the prompt or the check is at fault. The replies come from
  replies.py (written by hand) until record.py replaces them with Claude's.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { allPassed, whyFailed, type CheckData } from './workshop';

  type Version = 'before' | 'after';
  const VERSIONS = [
    { value: 'before', label: 'First prompt' },
    { value: 'after', label: 'Repaired prompt' },
  ];

  let data = $state<CheckData | null>(null);
  let version = $state<string>('before');
  let row = $state(0);
  let verdicts = $state<Record<string, 'reply' | 'check'>>({});

  onMount(async () => {
    data = await loadData<CheckData>('m06_working_with_llms/l05_prompting_claude', 'checks');
  });

  const v = $derived(version as Version);
  const chosen = $derived(data?.cases[row] ?? null);
  const graded = $derived(chosen ? chosen[v] : null);
  const failed = $derived(graded ? !allPassed(graded) : false);
  const key = $derived(`${version}:${row}`);
  const failures = $derived(data ? data.cases.filter((c) => !allPassed(c[v])).length : 0);
  const judged = $derived(Object.keys(verdicts).filter((k) => k.startsWith(`${version}:`)).length);
  const passes = (which: Version) =>
    data ? data.cases.filter((c) => allPassed(c[which])).length : 0;

  const judge = (verdict: 'reply' | 'check') => (verdicts[key] = verdict);
  function reset() {
    version = 'before';
    row = 0;
    verdicts = {};
  }
</script>

<Piece
  id="prompt-test"
  title="Six questions, four checks"
  data={data?.source === 'claude' ? 'real' : 'illustrative'}
  prompt="Pick a row with a cross and read the reply. Is the reply wrong, or is the check? Then do the same with the repaired prompt."
  source="lessons/m06_working_with_llms/l05_prompting_claude/checks.py"
  width="wide"
  grid={false}
  onreset={reset}
>
  <div class="bench">
    <table>
      <thead>
        <tr>
          <th scope="col">case</th>
          {#each data?.checks ?? [] as name (name)}<th scope="col">{name}</th>{/each}
        </tr>
      </thead>
      <tbody>
        {#each data?.cases ?? [] as c, i (c.id)}
          <tr class:is-current={i === row}>
            <th scope="row">
              <button type="button" aria-pressed={i === row} onclick={() => (row = i)}>
                {c.id}
              </button>
            </th>
            {#each c[v].passed as ok, j (j)}
              <td class:is-bad={!ok}>
                <span aria-hidden="true">{ok ? '✓' : '✕'}</span>
                <span class="sr-only">{ok ? 'passed' : 'failed'}</span>
              </td>
            {/each}
          </tr>
        {/each}
      </tbody>
    </table>
    <div class="reply" aria-live="polite">
      <p class="label">question</p>
      <p>{chosen?.question ?? ''}</p>
      <p class="label">reply</p>
      <p class="text">{graded?.reply ?? ''}</p>
      <p class="why">
        {#if chosen && graded && data}
          {#if failed}
            {whyFailed(chosen, graded, data.checks).join(' ')}
          {:else}
            Passes all four checks.
          {/if}
        {/if}
      </p>
      {#if verdicts[key] && graded?.verdict}
        <p class="verdict">
          <strong>
            {verdicts[key] === graded.verdict[0] ? 'We agree' : 'We see it differently'}: the {graded
              .verdict[0]} is wrong.
          </strong>
          {graded.verdict[1]}
        </p>
      {:else if verdicts[key]}
        <p class="verdict">You are the judge: nobody has reviewed this reply before you.</p>
      {/if}
    </div>
  </div>

  {#snippet readout()}
    <Readout label="first prompt" value={`${passes('before')} of 6 pass`} />
    <Readout label="repaired prompt" value={`${passes('after')} of 6 pass`} />
    <Readout label="failures judged" value={`${judged} of ${failures}`} />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Replies to" bind:value={version} options={VERSIONS} />
    <Button onclick={() => judge('reply')} disabled={!failed}>The reply is wrong</Button>
    <Button onclick={() => judge('check')} disabled={!failed}>The check is wrong</Button>
  {/snippet}
</Piece>

<style>
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  table {
    display: table;
    width: 100%;
    margin: 0;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  th,
  td {
    padding: 0.15rem 0.3rem;
    border-bottom: 1px solid var(--line);
    font-weight: 400;
    text-align: center;
    vertical-align: middle;
    color: var(--text-2);
  }
  th:first-child {
    padding-left: 0;
    text-align: left;
  }
  td {
    font-size: var(--fs-0);
    color: var(--c-prob);
  }
  td.is-bad {
    font-weight: 700;
    color: var(--c-grad);
  }
  tr.is-current {
    background: color-mix(in srgb, var(--text) 9%, transparent);
  }
  th button {
    width: 100%;
    min-height: 2.2rem;
    padding: 0 0.5rem;
    border: 0;
    background: none;
    font: inherit;
    text-align: left;
    white-space: nowrap;
    color: var(--text);
    cursor: pointer;
  }
  th button:hover {
    text-decoration: underline;
  }
  th button:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: -2px;
  }
  .reply {
    min-height: 21rem;
  }
  .reply p {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text);
  }
  .reply .label {
    margin: 0 0 0.1rem;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .reply .text {
    padding-left: 0.8rem;
    border-left: 2px solid var(--text-3);
    white-space: pre-wrap;
  }
  .reply .why {
    color: var(--text-2);
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  @media (max-width: 760px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
    th,
    td {
      padding-inline: 0.1rem;
    }
    .reply {
      min-height: 24rem;
    }
  }
</style>
