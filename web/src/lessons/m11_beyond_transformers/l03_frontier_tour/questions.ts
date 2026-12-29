/** Questions this lesson adds to the test of module 11. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'rounds-to-hear',
    question:
      'In a graph neural network, two nodes are connected by a path of 5 links and no shorter one. After how many rounds can the first influence the second?',
    answer: 5,
    tolerance: 0.1,
    explain: 'A message crosses one link per round, so it needs five.',
  },
  {
    type: 'choice',
    id: 'what-jepa-predicts',
    question: 'What does a JEPA predict about the hidden part of a video?',
    options: ['Its pixels', 'Its embedding', 'A sentence that describes it'],
    answer: 1,
    explain:
      'It compares embeddings, so details that do not matter for the meaning can be ignored. That is also why collapse is a danger.',
  },
]);
