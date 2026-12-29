import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'missing-end-token',
    question:
      'A team tunes a base model on conversations but leaves the end-of-turn token out of the loss. What do they notice?',
    options: [
      'The model refuses to answer',
      'The replies are good, but they run on until the length limit',
      'The model forgets the facts it knew',
    ],
    answer: 1,
    explain:
      'A token that is never graded is never learned as an output. The model has no reason to pick the token that ends the turn.',
  },
  {
    type: 'order',
    id: 'stream-order',
    question: 'Put the pieces of a ChatML stream in order, ready for the first reply.',
    items: [
      'The system message with its markers',
      'The user message with its markers',
      'The marker that starts an assistant turn',
    ],
    explain: 'The stream ends in an open assistant turn, and the model continues from there.',
  },
  {
    type: 'choice',
    id: 'edited-history',
    question:
      'A program changes one of the earlier replies before it sends your next message. What does the model do?',
    options: [
      'It notices that this is not what it said',
      'It takes the changed text as what was said',
      'It stops, because the conversation is not valid',
    ],
    answer: 1,
    explain:
      'The model keeps nothing between replies. The stream it receives is all the history it has.',
  },
]);
