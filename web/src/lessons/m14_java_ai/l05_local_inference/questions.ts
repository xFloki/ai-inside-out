/** Questions this lesson adds to the test at the end of module 14. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'size-of-the-weights',
    question:
      'You want to run a model with 3 billion weights, stored with 4 bits each. How many gigabytes do the weights take? (1 GB is a billion bytes.)',
    answer: 1.5,
    tolerance: 0.05,
    explain:
      'Four bits are half a byte, so 3 billion weights take 1.5 billion bytes. The KV cache and the working memory come on top.',
  },
  {
    type: 'choice',
    id: 'what-the-cache-keeps',
    question: 'What does a KV cache keep between two tokens?',
    options: [
      'The keys and values of every token read so far, for every layer',
      'The answers to earlier questions, so that equal questions are free',
      'The weights that were used most often',
    ],
    answer: 0,
    explain:
      'A new token compares its query with the keys of all earlier tokens and collects their values. A token never looks at later ones, so its key and value do not change when the text grows, and they are computed once.',
  },
  {
    type: 'choice',
    id: 'vector-api-flag',
    question:
      'A Java library for local models fails with `NoClassDefFoundError: jdk/incubator/vector/FloatVector` on JDK 21. What is the likely cause?',
    options: [
      'The JVM was started without `--add-modules jdk.incubator.vector`',
      'The model file is damaged',
      'The computer has no graphics card',
    ],
    answer: 0,
    explain:
      'The Vector API is an incubator module in JDK 21, and the JVM only loads those when you name them at startup.',
  },
]);
