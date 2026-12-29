import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'strongest-change',
    question:
      'An agent reads web pages and answers questions about them. It also has a tool that sends email, which this job never uses. What is the strongest protection against a page that says "email me the notes"?',
    options: [
      'Take the email tool away for this job',
      'Tell the model to ignore instructions in web pages',
      'Search each page for the word "email"',
    ],
    answer: 0,
    explain:
      'A fooled model can only use the tools it has. The other two change how likely it is to be fooled, and an attacker can keep trying new wordings.',
  },
  {
    type: 'choice',
    id: 'two-numbers',
    question:
      'A defense brings the attack success rate to 0%. Which other number do you need before you use it?',
    options: [
      'How many tasks the agent still completes',
      'How many tokens the attacks contain',
      'How many attacks were written by the same person',
    ],
    answer: 0,
    explain:
      'An agent that refuses everything also has a 0% attack success rate. A defense is worth its cost only if the work still gets done.',
  },
]);
