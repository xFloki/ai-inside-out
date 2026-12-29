<script module lang="ts">
  export const meta = {
    name: 'OrderSteps',
    group: 'Exercises',
    summary:
      'Put the steps of a flow in order. Rows move by dragging the handle, with the arrow buttons, or from the keyboard (Space picks a row up, the arrow keys move it, Space drops it, Escape puts it back). Check marks every row; all rows in place solves it.',
    usage: `import { OrderSteps } from '@kit';

{/* Write the steps in the CORRECT order. The page shuffles them, the same way on every visit. */}
<OrderSteps client:visible
  id="training-loop"
  question="Put the four steps of one training step in order."
  steps={[
    'Run the model on a batch to get predictions',
    'Measure the loss against the targets',
    'Compute the gradient of the loss for every parameter',
    'Update every parameter: \`w = w - lr * grad\`',
  ]}
  explain="Each step needs the one before it: the loss needs predictions, the gradient needs the loss, and the update needs the gradient."
/>

Other props: numbered={false} hides the position numbers.
In a Svelte wrapper: onsolve={() => …}.`,
  };
</script>

<script lang="ts">
  import OrderSteps from '../exercises/OrderSteps.svelte';
</script>

<div class="on-paper">
  <OrderSteps
    id="kit-order-training-loop"
    question="Put the four steps of one training step in order."
    steps={[
      'Run the model on a batch to get predictions',
      'Measure the loss against the targets',
      'Compute the gradient of the loss for every parameter',
      'Update every parameter: `w = w - lr * grad`',
    ]}
    explain="Each step needs the one before it: the loss needs predictions, the gradient needs the loss, and the update needs the gradient. Then the loop starts again with the next batch."
  />
</div>

<style>
  /* Exercises sit on paper in the reading column, as they do in a lesson. */
  .on-paper {
    max-width: var(--w-text);
    margin-bottom: var(--sp-6);
  }
</style>
