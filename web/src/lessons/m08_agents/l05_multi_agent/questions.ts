import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'worth-splitting',
    question: 'Which of these tasks is the best candidate for several subagents in parallel?',
    options: [
      'Collect the license of each of 40 libraries',
      'Write one function and the function that calls it',
      'Rewrite a story so that its tone is the same from start to end',
    ],
    answer: 0,
    explain:
      'The license of one library says nothing about the next, so no helper needs to know what another one found. The other two are one decision in several places.',
  },
  {
    type: 'choice',
    id: 'missing-detail',
    question:
      'The user said "prices in euros". The lead sends a helper the brief "find the price of model X", and the helper returns dollars. Why?',
    options: [
      'The helper only saw the brief, and the brief did not mention euros',
      'The helper forgot the start of the conversation because its context was full',
      'Helpers cannot follow instructions about format',
    ],
    answer: 0,
    explain:
      'A subagent starts with an empty context. What the user said lives in the lead’s context until the lead writes it down.',
  },
]);
