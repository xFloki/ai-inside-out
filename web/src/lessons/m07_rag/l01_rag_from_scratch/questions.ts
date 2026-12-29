/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'score-a-chunk',
    question:
      'A question has the vector `[0.6, 0.8]` and a chunk has `[0.8, 0.6]`. Both have length 1. What is their cosine similarity?',
    answer: 0.96,
    tolerance: 0.001,
    explain:
      'With unit vectors the cosine is the dot product: 0.6 × 0.8 + 0.8 × 0.6 = 0.48 + 0.48 = 0.96.',
  },
  {
    type: 'choice',
    id: 'says-not-mentioned',
    question:
      'A RAG assistant says the manual does not mention refunds. You know that it does, on page 12. What do you check first?',
    options: [
      'Whether the temperature of the model is 0',
      'Whether a chunk of page 12 was among the retrieved ones',
      'Whether the model saw the manual during training',
    ],
    answer: 1,
    explain:
      'The model only sees the retrieved chunks. If page 12 is not among them, its answer is reasonable for what it read, and the retriever is what failed.',
  },
  {
    type: 'choice',
    id: 'no-match-in-corpus',
    question:
      'You ask about something that none of your documents mention. What does top-k retrieval return?',
    options: [
      'Nothing, because no score is high enough',
      'An error',
      'The k chunks with the highest scores, as always',
    ],
    answer: 2,
    explain:
      'Retrieval ranks; it does not judge. Some k chunks always have the highest scores, so the model has to notice that they do not help.',
  },
]);
