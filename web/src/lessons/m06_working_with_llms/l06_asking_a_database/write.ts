/** The function the learner writes in this lesson: comparing two answers. Runs at build time. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const compare: WriteSpec = {
  id: 'm06-l06-write-same-rows',
  question: 'Decide whether two queries brought back the same answer.',
  task: 'Each answer is a list of rows, and each row is a tuple. The order of the rows does not matter, because nobody asked for one. How often a row appears does.',
  starter: `
def same_rows(found, expected):
    return found == expected
`,
  solution: `
def same_rows(found, expected):
    return sorted(found) == sorted(expected)
`,
  hints: [
    'If both lists are put in the same order first, `==` does the rest.',
    '`sorted(found)` gives a new list in order. Do the same to `expected` and compare the two.',
  ],
  calls: [
    "same_rows([('rpg', 66), ('puzzle', 86)], [('puzzle', 86), ('rpg', 66)])",
    "same_rows([('Ana',), ('Ana',), ('Luis',)], [('Ana',), ('Luis',)])",
    'same_rows([(0,)], [(17,)])',
    'same_rows([], [(17,)])',
  ],
  mistakes: [
    {
      code: `
def same_rows(found, expected):
    return found == expected
`,
      say: 'The first call has the same rows in another order. SQL promises no order unless the query has an `ORDER BY`, so this check fails right answers.',
    },
    {
      code: `
def same_rows(found, expected):
    return set(found) == set(expected)
`,
      say: 'A set forgets how often a row appears. The second answer lists Ana twice, the classic sign of a join that multiplied rows, and this check lets it pass.',
    },
    {
      code: `
def same_rows(found, expected):
    return len(found) == len(expected)
`,
      say: 'This only counts the rows. 0 customers and 17 customers are both one row.',
    },
  ],
  right:
    'With this function and a list of questions whose answers you trust, you can score any model, prompt or change on your own database.',
};
