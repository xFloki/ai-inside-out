/** Questions this lesson adds to the test at the end of module 5. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'readable-is-not-used',
    question:
      'A probe on block 5 reads the language of a sentence with 99% accuracy; with shuffled labels it scores no better than chance. What has been shown?',
    options: [
      'Block 5 is where the model detects the language',
      'The language can be read from the stream at block 5 with a linear rule',
      'The model uses the language at block 5 to choose its next word',
    ],
    answer: 1,
    explain:
      'A probe shows that information is available. To show that the model uses it you have to change it and watch the output change, and the information may already have been there in earlier blocks.',
  },
  {
    type: 'choice',
    id: 'lens-same-weights',
    question: 'What does the logit lens have to train before it can read block 3 of a model?',
    options: [
      'Nothing: it reuses the final LayerNorm and the unembedding of the model itself',
      'One linear classifier for block 3',
      'A dictionary of features for block 3',
    ],
    answer: 0,
    explain:
      'The lens applies the last two steps of the model early. A classifier per layer is a probe, and a trained dictionary of features is a sparse autoencoder.',
  },
]);
