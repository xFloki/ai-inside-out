import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'refused-edit',
    question:
      'The model asks to replace `return total` in a file where that line appears twice. The edit tool requires exactly one match. What should happen?',
    options: [
      'The tool refuses and says so, and the model sends a longer piece of the old text',
      'The tool replaces both, since the model asked for it',
      'The tool replaces the first one and reports success',
    ],
    answer: 0,
    explain:
      'Guessing which one was meant could damage the file without anybody noticing. An error in the context is cheap: the model reads it and adds a line that makes the match unique.',
  },
  {
    type: 'order',
    id: 'one-click',
    question: 'An agent has to press a button on a screen. Put one careful click in order.',
    items: [
      'Take a screenshot',
      'Choose the coordinates of the button',
      'Click',
      'Take another screenshot to see what changed',
    ],
    explain:
      'The answer to a click says only that it was sent. The second screenshot is the check that a coding agent gets from its tests.',
  },
]);
