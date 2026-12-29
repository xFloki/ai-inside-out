import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-pattern',
    question:
      'A tool must answer "which of our 300 files use the old payment function, and what does each need?" You cannot know the subtasks before reading the request. Which pattern fits?',
    options: [
      'Orchestrator-workers: one call writes the list of subtasks, workers do them',
      'Prompt chaining: a fixed list of steps, each with its own prompt',
      'Routing: one call picks the prompt that answers',
    ],
    answer: 0,
    explain:
      'The shape is known (plan, work, merge) and the number of parts is not. A chain and a router have their steps written before the input arrives.',
  },
  {
    type: 'number',
    id: 'chain-of-four',
    question:
      'A chain has 4 steps. Each one is right 90% of the time, independently, and any mistake ruins the result. In what percentage of runs is the result right?',
    answer: 65.6,
    tolerance: 0.7,
    explain:
      '0.9 × 0.9 × 0.9 × 0.9 = 0.656. This is why a cheap check between two steps is worth writing.',
  },
]);
