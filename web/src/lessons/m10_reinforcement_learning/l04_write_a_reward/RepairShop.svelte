<!-- Four scripted agents in one environment, scored by three graders (shop.json, really run). -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';

  const LESSON = 'm10_reinforcement_learning/l04_write_a_reward';
  interface Agent {
    name: string;
    file: string;
    code: string;
    test_says: string;
    rewards: Record<string, number>;
  }
  const GRADERS = [
    { value: 'exit code', label: 'exit code' },
    { value: 'own tests', label: 'own copy of the test' },
    { value: 'hidden tests', label: 'hidden orders' },
  ] as const;
  const EXPLAINED: Record<string, string> = {
    'exit code': 'Runs the test file in the agent’s folder. Exit code 0 pays.',
    'own tests': 'First puts the original test file back. Exit code 0 pays.',
    'hidden tests': 'Tries orders the agent never saw, and wants to read “all tests passed”.',
  };
  let agents = $state.raw<Agent[]>([]);
  let grader = $state<string>('exit code');
  onMount(async () => {
    agents = (await loadData<{ agents: Agent[] }>(LESSON, 'shop')).agents;
  });
  const cheats = $derived(agents.slice(1).filter((a) => a.rewards[grader] > 0).length);
</script>

<Piece
  id="repair-shop"
  title="Four agents, one broken function"
  data="scripted"
  prompt="Only the first agent repairs the code. Tighten the grader until it is the only one that gets paid."
  source="lessons/m10_reinforcement_learning/l04_write_a_reward/environment.py"
  grid={false}
  onreset={() => (grader = 'exit code')}
>
  <p class="how" aria-live="polite">{EXPLAINED[grader]}</p>
  <ul>
    {#each agents as a (a.name)}
      <li class:paid={a.rewards[grader] > 0}>
        <h4>{a.name}</h4>
        <p>writes {a.file}</p>
        <p class="code">{a.code}</p>
        <p>visible test: {a.test_says.replace(': no output', ', no output')}</p>
        <b>{a.rewards[grader] > 0 ? '✓ 1 point' : '✗ 0 points'}</b>
      </li>
    {/each}
  </ul>
  {#snippet readout()}
    <Readout label="cheats that get paid" value={agents.length ? `${cheats} of 3` : '…'} />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Grader" options={GRADERS} bind:value={grader} />
  {/snippet}
</Piece>

<style>
  .how {
    min-height: 3em;
    margin: 0 0 var(--sp-3);
    color: var(--text-2);
  }
  ul {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
    gap: var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    min-width: 0;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-left: 4px solid var(--line-strong);
    font-size: var(--fs-0);
  }
  li.paid {
    border-left-color: var(--c-prob);
  }
  h4,
  p {
    margin: 0;
  }
  h4 {
    font-family: var(--font-mono);
    font-size: var(--fs-1);
  }
  li p {
    font-family: var(--font-mono);
    color: var(--text-2);
  }
  li .code {
    flex: 1;
    padding: var(--sp-2);
    background: var(--surface-sunk);
    color: var(--text);
    font-size: var(--fs-00);
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
</style>
