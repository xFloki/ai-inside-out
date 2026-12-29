import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-span',
    question:
      'A trace shows this: the search returned the right page, the model wrote the opposite of what the page says, and the output guard passed it. Where does the wrong answer come from?',
    options: ['The search', 'The model', 'The input guard'],
    answer: 1,
    explain:
      'The model had the right page in front of it. The guard failed to catch the mistake, but it did not make it.',
  },
  {
    type: 'number',
    id: 'four-times-the-sample',
    question:
      'You read 50 random answers and estimate the error rate within 14 percentage points. About how many do you have to read to get within 7?',
    answer: 200,
    tolerance: 5,
    unit: 'answers',
    explain:
      'The margin shrinks with the square root of the sample. Half the margin takes four times the answers.',
  },
  {
    type: 'choice',
    id: 'redact-first',
    question:
      'An app writes every question to a log and then removes card numbers before calling the model. What is wrong with that order?',
    options: [
      'Nothing: the model never sees the number',
      'The log now holds the card numbers, and logs are read by many people and tools',
      'The model needs the card number to answer',
    ],
    answer: 1,
    explain:
      'A trace is a copy of whatever goes into it. Private details have to be removed before anything is recorded, not only before the model.',
  },
]);
