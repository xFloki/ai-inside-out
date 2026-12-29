<!--
  Two buttons, one logit. Each press pays, and the policy moves toward what was pressed, in
  proportion to the pay. With a baseline, only pay above the average moves it that way.
-->
<script lang="ts">
  import { Button, Piece, Toggle } from '@kit';
  import { fmt, fmtPct, fmtSigned } from '@core/format';
  import { pressButton, sigmoid } from './policy';

  const PAY = [1, 3] as const;
  let z = $state(0);
  let useBaseline = $state(false);
  let last = $state<{ action: 0 | 1; advantage: number; change: number } | null>(null);
  const p = $derived(sigmoid(z));

  function press(action: 0 | 1) {
    const advantage = PAY[action] - (useBaseline ? 2 : 0);
    const next = pressButton(z, action, PAY[action], useBaseline ? 2 : 0);
    last = { action, advantage, change: sigmoid(next) - sigmoid(z) };
    z = next;
  }
  function restart() {
    z = 0;
    last = null;
  }
  const NAME = ['left', 'right'];
</script>

<Piece
  id="two-buttons"
  title="Two buttons and a policy"
  data="real"
  prompt="Press left once. It is the worse button. What happens to its probability? Switch on the baseline and press it again."
  source="lessons/m10_reinforcement_learning/l02_policy_gradients/test_policy_gradients.py"
  width="text"
  onreset={() => {
    useBaseline = false;
    restart();
  }}
>
  <div class="policy" role="img" aria-label={`Left ${fmtPct(1 - p)}, right ${fmtPct(p)}`}>
    <div style:flex-grow={1 - p}><span>left</span><b>{fmtPct(1 - p)}</b></div>
    <div style:flex-grow={p}><span>right</span><b>{fmtPct(p)}</b></div>
  </div>
  <p class="said" aria-live="polite">
    {#if last}
      You pressed {NAME[last.action]}. It paid {PAY[last.action]}{useBaseline
        ? `, and the usual is 2, so the push is ${fmtSigned(last.advantage, 0)}`
        : ''}. The probability of {NAME[last.action]} went
      {(last.action === 1) === last.change > 0 ? 'up' : 'down'} by {fmt(
        Math.abs(last.change) * 100,
        1,
      )}
      points.
    {:else}
      The policy starts undecided: 50% each.
    {/if}
  </p>
  {#snippet controls()}
    <Button onclick={() => press(0)}>Press left (pays 1)</Button>
    <Button onclick={() => press(1)}>Press right (pays 3)</Button>
    <Toggle label="Subtract a baseline of 2" bind:checked={useBaseline} onchange={restart} />
  {/snippet}
</Piece>

<style>
  .policy {
    display: flex;
    gap: 2px;
    height: 5.5rem;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  .policy div {
    flex-basis: 0;
    min-width: 4rem;
    display: grid;
    place-content: center;
    justify-items: center;
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-prob) 30%, var(--surface));
    color: var(--text);
  }
  .policy span {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .said {
    min-height: 4.5em;
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    color: var(--text);
  }
</style>
