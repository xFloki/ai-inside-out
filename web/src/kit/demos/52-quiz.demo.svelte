<script module lang="ts">
  export const meta = {
    name: 'Quiz',
    group: 'Exercises',
    summary:
      'One multiple-choice question. A wrong pick gets its own feedback and can be retried or revealed. Solving it (not revealing it) is saved as done for the lesson, and it comes back solved on a later visit.',
    usage: `import { Quiz } from '@kit';

<Quiz client:visible
  id="lr-too-high"
  question="The loss doubles at every step. What should you change first?"
  options={['Add more training data', 'Lower the \`learning_rate\`', 'Train for more steps']}
  answer={1}
  explain="A loss that grows means every step overshoots the minimum. Smaller steps stop that."
  explanations={[
    'More data changes the loss surface a little, but each step still overshoots.',
    '',
    'More steps of a diverging run only take you further away.',
  ]}
/>

explanations[i] is the feedback for picking option i when it is wrong.`,
  };
</script>

<script lang="ts">
  import Quiz from '../Quiz.svelte';
</script>

<div class="on-paper">
  <Quiz
    id="kit-quiz-lr-too-high"
    question="The loss doubles at every step. What should you change first?"
    options={['Add more training data', 'Lower the `learning_rate`', 'Train for more steps']}
    answer={1}
    explain="A loss that grows means every step overshoots the minimum. Smaller steps stop that."
    explanations={[
      'More data changes the loss surface a little, but each step still overshoots.',
      '',
      'More steps of a diverging run only take you further away.',
    ]}
  />
</div>

<style>
  /* Exercises sit on paper in the reading column, as they do in a lesson. */
  .on-paper {
    max-width: var(--w-text);
    margin-bottom: var(--sp-6);
  }
</style>
