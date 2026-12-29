<script module lang="ts">
  export const meta = {
    name: 'WriteCode',
    group: 'Exercises',
    summary:
      'A short function the learner writes in the lesson. Real Python runs it in the browser, compares it with the solution and recognizes the usual mistakes. Python is downloaded on the first run.',
    usage: `The task is data, in web/src/lessons/<lessonId>/write.ts:

import type { WriteSpec } from '@kit/exercises/write-code';
export const merge: WriteSpec = { id, question, starter, solution, hints, calls, mistakes, right, … };

In lesson MDX (an island, so it needs client:visible):

import { WriteCode } from '@kit';
import { merge } from '@lessons/m03_text_to_numbers/l01_tokenization/write';

<WriteCode client:visible {...merge} />

Never write down an expected result: Python runs \`solution\` on the same \`calls\`. Every entry of
\`mistakes\` is a wrong program with the sentence it deserves. src/build/write-code.test.ts runs them all.`,
  };
</script>

<script lang="ts">
  import { merge } from '@lessons/m03_text_to_numbers/l01_tokenization/write';
  import WriteCode from '../exercises/WriteCode.svelte';
</script>

<div class="on-paper"><WriteCode {...merge} id="kit-write-merge" /></div>

<style>
  .on-paper {
    max-width: var(--w-text);
  }
</style>
