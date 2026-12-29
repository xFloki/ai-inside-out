<script module lang="ts">
  export const meta = {
    name: 'Predict',
    group: 'Exercises',
    summary:
      'Commit a prediction, then see the result. The learner types a number, moves a slider or picks an option and locks it in; only then do the answer, the comparison and the explanation appear. Locking in counts as done, right or wrong.',
    usage: `import { Predict } from '@kit';

{/* A number, typed. "Spot on" within tolerance (default 5% of the answer), "Close" within 3 times that. */}
<Predict client:visible
  id="one-step"
  question="With a learning rate of 0.1 and a gradient of -4, how much does \`w\` change in one step?"
  answer={0.4}
  explain="The update is \`w = w - lr * grad\`, here \`w - 0.1 * (-4)\`: \`w\` goes up by 0.4."
/>

{/* min and max add a slider. format="pct": answer, min, max, step and tolerance are fractions,
    the learner reads and types percent. Whatever is between the tags is the reveal: it is
    only shown after the learner has locked in. */}
<Predict client:visible
  id="softmax-first"
  question="Softmax turns the logits \`[2, 1, 0]\` into probabilities. How much goes to the first token?"
  answer={0.665} min={0} max={1} step={0.01} format="pct"
  explain="\`e^2\` is 7.39 and the three exponentials add up to 11.1, so the first token gets about 67%."
>
  The other two tokens get 24% and 9%. Each step of 1 in the logits is a factor of 2.72 in probability.
</Predict>

{/* options make it a choice; answer is then an index, from 0. */}
<Predict client:visible
  id="lower-temperature"
  question="You lower the temperature from 1.0 to 0.2. What happens to the most likely token?"
  options={['Its probability goes up', 'Its probability goes down', 'Nothing changes']}
  answer={0}
  explain="Dividing the logits by a number below 1 stretches the gaps between them."
/>

Other props: tolerance, unit ("tokens"), format ('auto' | 'int' | 'pct'), digits.
In a Svelte wrapper: onreveal={(guess, restored) => …}, onreset={() => …}, and the reveal as children.`,
  };
</script>

<script lang="ts">
  import { fmtPct } from '@core/format';
  import Predict from '../exercises/Predict.svelte';

  // Softmax of the logits in the second question, so the page shows what the code computes.
  const logits = [2, 1, 0];
  const exps = logits.map((z) => Math.exp(z));
  const total = exps.reduce((a, b) => a + b, 0);
  const probs = exps.map((e) => e / total);
</script>

<div class="on-paper">
  <Predict
    id="kit-predict-step"
    question="With a learning rate of 0.1 and a gradient of -4, how much does `w` change in one step?"
    answer={0.4}
    explain="The update is `w = w - lr * grad`. Here that is `w - 0.1 * (-4)`, so `w` goes up by 0.4. A negative gradient means the loss falls as `w` grows, so the step raises `w`."
  />

  <Predict
    id="kit-predict-softmax"
    question="Softmax turns the logits `[2, 1, 0]` into probabilities. How much goes to the first token?"
    answer={probs[0]}
    min={0}
    max={1}
    step={0.01}
    format="pct"
    explain="Softmax raises e to each logit and divides by the sum: `e^2` is 7.39, and 7.39 + 2.72 + 1 is 11.1. The first token gets 7.39 / 11.1."
  >
    <p>
      The other two tokens get {fmtPct(probs[1], 0)} and {fmtPct(probs[2], 0)}. Only the gaps
      between logits matter: <code>[12, 11, 10]</code> gives the same three probabilities.
    </p>
  </Predict>

  <Predict
    id="kit-predict-temperature"
    question="You lower the temperature from 1.0 to 0.2. What happens to the most likely token?"
    options={['Its probability goes up', 'Its probability goes down', 'Nothing changes']}
    answer={0}
    explain="Dividing the logits by a number below 1 stretches the gaps between them, so softmax puts more of the probability on the largest one."
  />
</div>

<style>
  /* Exercises sit on paper in the reading column, as they do in a lesson. */
  .on-paper {
    max-width: var(--w-text);
    margin-bottom: var(--sp-6);
  }
</style>
