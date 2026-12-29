/** Questions this lesson adds to the test at the end of module 1. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'gini-one-in-four',
    question:
      'A region of a tree holds one point of class 1 and three of class 0. What is its Gini impurity, `2 * p * (1 - p)`?',
    answer: 0.375,
    tolerance: 0.005,
    explain: 'The share of class 1 is 0.25, so the impurity is 2 × 0.25 × 0.75 = 0.375.',
  },
  {
    type: 'choice',
    id: 'grams-to-milligrams',
    question:
      'One column of a table changes from grams to milligrams, so its numbers are 1,000 times larger. Nothing is rescaled. Which model gives the same answers as before?',
    options: ['A decision tree', 'k-NN', 'Neither'],
    answer: 0,
    explain:
      'The tree only asks on which side of a threshold a value falls, and the threshold grows by 1,000 too. For k-NN the column now dominates every distance, so the neighbors change.',
  },
  {
    type: 'choice',
    id: 'same-tree-hundred-times',
    question:
      'You build a forest of 100 trees, but by mistake all of them study the same rows and see every feature at every split. How does it compare with one tree?',
    options: ['It is much better', 'It gives the same answers', 'It overfits 100 times more'],
    answer: 1,
    explain:
      'The same data and the same rule give the same tree, and the average of 100 identical answers is that answer. A forest needs trees that make different mistakes.',
  },
]);
