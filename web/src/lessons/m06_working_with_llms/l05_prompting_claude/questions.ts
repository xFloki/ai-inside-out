/** Questions this lesson adds to the test at the end of module 6. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'order',
    id: 'long-document-request',
    question:
      'You ask Claude about three long contracts. Put the parts of the request in the recommended order.',
    items: [
      'System prompt: who reads the answer, the rules and the format',
      'The three contracts, each in its own tags with its name',
      'The question',
    ],
    explain:
      'The system prompt always comes first. In your message, long documents go at the top and the question at the end.',
  },
  {
    type: 'choice',
    id: 'reason-over-capitals',
    question:
      'Which line is most likely to help a current Claude model with cases you did not foresee?',
    options: [
      'NEVER use abbreviations, this is VERY IMPORTANT',
      'Write every word in full, because the text is read aloud to people who do not know our abbreviations',
      'Try to avoid abbreviations if you can',
    ],
    answer: 1,
    explain:
      'It says what to do and why. From the reason, Claude can also work out what to do with symbols or part numbers.',
  },
  {
    type: 'choice',
    id: 'error-400',
    question:
      'You move an old program to Claude Opus 5.6 by changing only the model name, and every call returns error 400. What do you look at first?',
    options: [
      'Whether the prompt is too vague',
      'Whether it sends temperature, a thinking budget, or the start of the answer',
      'Whether the prompt needs more examples',
    ],
    answer: 1,
    explain:
      'An error 400 means the request itself was not accepted. A vague prompt is a valid request that gets a poor answer.',
  },
]);
