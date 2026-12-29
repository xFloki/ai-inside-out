import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'latency-by-hand',
    question:
      'A request waits 300 ms in the queue. Reading its prompt takes 200 ms and gives the first token. The answer has 21 tokens and each step takes 50 ms. After how many milliseconds does the last token arrive?',
    answer: 1500,
    unit: 'ms',
    explain:
      'The first token comes at 300 + 200 = 500 ms. The other 20 tokens take 20 × 50 = 1,000 ms more.',
  },
  {
    type: 'choice',
    id: 'half-empty-and-slow',
    question:
      'A server with static batching has a long queue, yet its slots are empty half of the time. Which kind of traffic produces that?',
    options: [
      'Every answer has the same length',
      'Short answers share their group with a few very long ones',
      'Every prompt is very short',
    ],
    answer: 1,
    explain:
      'A finished answer leaves its slot empty until the longest one of the group ends. With answers of equal length, all of them end together and no slot waits.',
  },
  {
    type: 'choice',
    id: 'cheaper-tokens',
    question:
      'You rent one machine by the hour, and it serves one request at a time around the clock. Which change makes each token cheaper?',
    options: [
      'Streaming the answers',
      'Serving several requests in one batch',
      'Showing the answer only when it is complete',
    ],
    answer: 1,
    explain:
      'The hour costs the same, so a token gets cheaper only when more tokens come out of the hour. A batch does that. Streaming changes when people see the tokens, not how many there are.',
  },
]);
