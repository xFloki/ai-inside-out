<!--
  The instruction names four queues. Only the order of the names changes, and the
  answers change with it. Outlines mark the truth: 10 messages per queue.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import type { LabelOrder } from './grid';

  let data = $state<LabelOrder | null>(null);
  let first = $state('billing');

  onMount(async () => {
    data = await loadData<LabelOrder>('m06_working_with_llms/l01_prompting', 'label_order');
  });

  const QUEUES = ['billing', 'shipping', 'technical', 'account'];
  const run = $derived(data?.orders.find((o) => o.order[0] === first) ?? null);
  const other = $derived(run ? 40 - QUEUES.reduce((n, q) => n + run.answers[q], 0) : 0);
  const names = $derived(
    run ? `${run.order.slice(0, 3).join(', ')} or ${run.order[3]}` : 'billing, …',
  );
</script>

<Piece
  id="label-order"
  title="Same words, another order"
  data="real"
  prompt="Put each queue first in turn. Which queue does the model overuse, and does it ever use all four?"
  source="lessons/m06_working_with_llms/l01_prompting/record.py"
  width="text"
  grid={false}
  onreset={() => (first = 'billing')}
>
  <p class="line">
    Decide which support queue should handle the customer message: <b>{names}</b>.
  </p>
  {#if run}
    <BarList
      label="How often the model answered each queue, out of 40 messages. The outline marks the true number, 10."
      items={QUEUES.map((q) => ({ label: q, value: run.answers[q] }))}
      compare={[10, 10, 10, 10]}
      compareLabel="true number"
      kind="prob"
      max={40}
      format={(v) => String(v)}
    />
  {/if}
  {#snippet readout()}
    <Readout label="right" hint="of 40" value={String(run?.correct ?? 0)} large />
    <p class="note">
      Bars: answers of the model. Outlines: the truth, 10 messages per queue.
      {#if other > 0}{other} answer was not a queue name.{/if}
    </p>
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Named first"
      bind:value={first}
      options={QUEUES.map((q) => ({ value: q, label: q }))}
    />
  {/snippet}
</Piece>

<style>
  .line {
    margin: 0 0 var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
  }
  .line b {
    font-weight: 500;
    color: var(--c-token);
  }
  .note {
    margin: 0;
    max-width: 22rem;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
  }
</style>
