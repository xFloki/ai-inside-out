/** Questions this lesson adds to the test at the end of its module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'tokens-read',
    question:
      'An agent takes three steps. The model reads 400 tokens at step 1, 500 at step 2 and 650 at step 3. How many tokens has it read in total?',
    answer: 1550,
    tolerance: 0.001,
    explain:
      'Every step reads the whole transcript again, so the steps add up: 400 + 500 + 650 = 1,550.',
  },
  {
    type: 'choice',
    id: 'invented-result',
    question:
      'In a text-based agent, one reply contains an action, an observation and a final answer. No tool ran. What is missing from the loop?',
    options: [
      'A larger step limit',
      'A stop sequence before the observation',
      'A better description of the tools',
    ],
    answer: 1,
    explain:
      'Without the stop sequence the model goes on writing and makes up the result of its own action. The stop hands the turn to your code.',
  },
  {
    type: 'choice',
    id: 'workflow-or-agent',
    question:
      'Every night a job reads the same two files, adds two numbers and emails the total. What should you build?',
    options: ['An agent with three tools', 'A plain script', 'An agent with a step limit of three'],
    answer: 1,
    explain:
      'The steps never change, so there is no decision for a model to make. A script is cheaper and gives the same result every time.',
  },
]);
