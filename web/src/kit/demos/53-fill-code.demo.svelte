<script module lang="ts">
  export const meta = {
    name: 'FillCode',
    group: 'Exercises',
    summary:
      'A piece of code with blanks, set on paper. The learner types the missing parts and checks them; spacing does not matter, the code does. A Svelte wrapper can add a Run button that executes whatever is in the blanks.',
    usage: `In lesson MDX (an island, so it needs client:visible):

import { FillCode } from '@kit';

<FillCode client:visible
  id="gd-update"
  question="Complete the update so that each step moves \`w\` and \`b\` downhill."
  code={\`
    w, b = 0.0, 0.0
    learning_rate = 0.1
    for step in range(100):
        dw, db = gradients(w, b, x, y)  # the slope of the loss
        w = {{1}}
        b = b - learning_rate * {{2}}
    print(f"w={w:.2f} b={b:.2f}")
  \`}
  blanks={[
    {
      accept: ['w - learning_rate * dw', 'w - dw * learning_rate', 'w - (learning_rate * dw)'],
      hint: 'The gradient points uphill. Step the other way, scaled by \`learning_rate\`.',
      width: 22,
    },
    { accept: ['db'], hint: 'Each parameter moves along its own gradient.' },
  ]}
  explain="The gradient points uphill, so the update subtracts it, scaled by \`learning_rate\`."
  output="w=0.50 b=1.50"
/>

Blanks are {{1}}, {{2}}, … in \`code\`, in the order of \`blanks\`. Answers are compared after
normalizing: "w-learning_rate*dw" matches "w - learning_rate * dw", 0.10 matches 0.1, 'a' matches "a".
Other props: lang ("python": the label, and how comments are found).

From a .svelte wrapper, \`run\` adds a Run button (functions cannot cross from MDX into an island):

<script lang="ts">
  import { FillCode } from '@kit';
  const run = ([lr, steps]: string[]) => \`loss \${train(Number(lr), Number(steps)).toFixed(4)}\`;
<\/script>

<FillCode id="gd-steps" question="…" code={CODE} blanks={BLANKS} explain="…"
  {run} onsolved={() => (unlocked = true)} />

run(values) gets the text of every blank and returns what the program prints (a string or a
promise of one). An error it throws is shown in the output box, labeled "Error".`,
  };
</script>

<script lang="ts">
  import FillCode from '../exercises/FillCode.svelte';

  // The three points of the reference lesson. Everything printed below is computed from them.
  const POINTS: [number, number][] = [
    [0, 1],
    [1, 3],
    [2, 2],
  ];

  const loss = (w: number, b: number) =>
    POINTS.reduce((sum, [x, y]) => sum + (w * x + b - y) ** 2, 0) / POINTS.length;

  /** The loop the code on the page shows, in TypeScript. */
  function train(learningRate: number, steps: number) {
    let w = 0;
    let b = 0;
    for (let step = 0; step < steps; step++) {
      let dw = 0;
      let db = 0;
      for (const [x, y] of POINTS) {
        const error = w * x + b - y;
        dw += (2 * error * x) / POINTS.length;
        db += (2 * error) / POINTS.length;
      }
      w -= learningRate * dw;
      b -= learningRate * db;
    }
    return { w, b, loss: loss(w, b) };
  }

  /** What Python prints for f"{x:.4f}". */
  function f4(x: number): string {
    if (Number.isNaN(x)) return 'nan';
    if (!Number.isFinite(x)) return x > 0 ? 'inf' : '-inf';
    return Math.abs(x) >= 2 ** 53 ? `${BigInt(x)}.0000` : x.toFixed(4);
  }

  const UPDATE = `
    w, b = 0.0, 0.0
    learning_rate = 0.1
    for step in range(100):
        dw, db = gradients(w, b, x, y)  # the slope of the loss
        w = {{1}}
        b = b - learning_rate * {{2}}
    print(f"w={w:.2f} b={b:.2f}")
  `;
  const fitted = train(0.1, 100);

  const STEPS = `
    w, b = 0.0, 0.0
    learning_rate = {{1}}
    for step in range({{2}}):
        dw, db = gradients(w, b, x, y)
        w = w - learning_rate * dw
        b = b - learning_rate * db
    print(f"loss {loss(w, b, x, y):.4f}")
  `;
  const TARGET = 0.51;
  const TENS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
  const enough = TENS.find((steps) => train(0.1, steps).loss < TARGET) ?? 100;

  function run([rate, steps]: string[]): string {
    const learningRate = Number(rate);
    if (rate.trim() === '' || Number.isNaN(learningRate)) {
      throw new Error(`learning_rate needs a number, not "${rate.trim()}".`);
    }
    if (!/^\d+$/.test(steps.trim())) {
      throw new Error(`range() needs a whole number of steps, not "${steps.trim()}".`);
    }
    if (Number(steps) > 10_000) throw new Error('This example runs 10,000 steps at most.');
    return `loss ${f4(train(learningRate, Number(steps)).loss)}`;
  }
</script>

<div class="on-paper">
  <FillCode
    id="kit-fill-update"
    question="Complete the update so that each step moves `w` and `b` downhill."
    code={UPDATE}
    blanks={[
      {
        accept: [
          'w - learning_rate * dw',
          'w - dw * learning_rate',
          'w - (learning_rate * dw)',
          'w - (dw * learning_rate)',
        ],
        hint: 'The gradient points uphill. Step the other way, scaled by `learning_rate`.',
        width: 22,
      },
      { accept: ['db'], hint: 'Each parameter moves along its own gradient.' },
    ]}
    explain="The gradient points uphill, so the update subtracts it, scaled by `learning_rate`. After 100 steps the line is at the best fit for the three points."
    output={`w=${fitted.w.toFixed(2)} b=${fitted.b.toFixed(2)}`}
  />

  <FillCode
    id="kit-fill-run"
    question={`With a learning rate of 0.1, how many steps does the loop need to print a loss under ${TARGET}? Find the smallest answer in tens.`}
    code={STEPS}
    blanks={[
      { accept: ['0.1'], hint: 'The question fixes `learning_rate` at 0.1.', width: 5 },
      {
        accept: [String(enough)],
        hint: 'Run it with 10, 20, 30 and so on, and read the loss each time.',
        width: 5,
      },
    ]}
    explain={`After ${enough} steps the loss is ${f4(train(0.1, enough).loss)}; after ${enough - 10} it is still ${f4(train(0.1, enough - 10).loss)}. No line gets under 0.5 for these three points, so the later steps gain very little. Now change the learning rate to 0.6 and run it again to see the same loop diverge.`}
    {run}
  />
</div>

<style>
  /* The gallery page is wider than a lesson's reading column: keep both exercises in one. */
  .on-paper {
    max-width: var(--w-text);
  }
</style>
