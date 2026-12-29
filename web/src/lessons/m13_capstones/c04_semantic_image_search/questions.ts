/** Questions this lesson adds to the test at the end of module 13. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'image-search-empty-result',
    question:
      'Your image search is live. A user searches for “a cat” in a folder without cats, and still gets eight photos. What is going on?',
    options: [
      'The index is broken',
      'The search sorts all photos, so something is always first',
      'CLIP does not know what a cat is',
    ],
    answer: 1,
    explain:
      'Cosine similarity gives every photo a score, and sorting always has a first place. To answer “nothing here” you need a threshold, tested on searches that have no right photo.',
  },
  {
    type: 'choice',
    id: 'image-search-new-photos',
    question:
      'You add 100 photos to a folder of 50,000 that is already indexed with CLIP. What has to be computed again?',
    options: [
      'All 50,100 photo vectors',
      'The 100 new photo vectors',
      'Nothing: the model must be trained again first',
    ],
    answer: 1,
    explain:
      'A photo vector depends only on its photo and the model. New photos add new rows. Only a change of model makes the old rows useless.',
  },
]);
