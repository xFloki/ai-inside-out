import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'storm-of-tickets',
    question:
      'A loop answers support tickets at night. At 04:00 the payment service goes down and 300 tickets arrive in ten minutes. What should the loop do?',
    options: [
      'Answer them all, because that is what it is for',
      'Stop, and send one message to the person on call',
      'Try each ticket more times, until the checks pass',
    ],
    answer: 1,
    explain:
      'So many alarms at once usually share one cause, and it is not in the tickets. Answering 300 times costs money and may tell 300 customers something wrong. A breaker stops the loop and asks for a person once.',
  },
  {
    type: 'choice',
    id: 'quiet-mistake',
    question:
      'A loop translates product texts. Its only check is "the result is not empty". It has run for a month without one failed check. What do you know about its translations?',
    options: [
      'They are good, because no check failed in a month',
      'They are not empty',
      'The model makes no mistakes with short texts',
    ],
    answer: 1,
    explain:
      'A green check says only what the check looks at. To learn more, have a person read a sample, and turn the mistakes they find into new checks and cases.',
  },
]);
