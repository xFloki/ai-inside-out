import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-gate',
    question:
      'A recipe app asks a model for ingredients as JSON. A colleague renames the field `grams` to `weight` in the code that reads the answer, and forgets the prompt. The tests use a stand-in model, whose fixed answer the colleague changed as well. What finds the mistake first?',
    options: [
      'The tests with the stand-in model',
      'Building and starting the container',
      'A few fixed recipes sent to the real model',
    ],
    answer: 2,
    explain:
      'The stand-in now says what the new code expects, so the tests pass, and the container starts without asking a model anything. Only the real model still reads the old prompt and answers with `grams`.',
  },
  {
    type: 'choice',
    id: 'what-to-note',
    question:
      'A translation service gets faster on Tuesday, and on Friday customers complain. Every request had status 200. Which note, written for each request, points at the cause most directly?',
    options: [
      'The name of the model that answered',
      'The status code of the request',
      'The number of requests in that hour',
    ],
    answer: 0,
    explain:
      'A change of speed with no change in the code suggests that something else answers now. The name of the model shows it at a glance. The status was fine all the time, and the number of requests says nothing about who answered them.',
  },
  {
    type: 'number',
    id: 'alarm-count',
    question:
      'An alarm rings when more than 15% of the last 40 requests went to a person. How many of the 40 does it take?',
    answer: 7,
    tolerance: 0,
    explain: '15% of 40 is 6, and the alarm wants more than that. The seventh one sets it off.',
  },
]);
