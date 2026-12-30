/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'rows-left',
    question:
      'A search keeps the 80 nearest rows and then drops those from other customers. Your customer owns 5% of the rows, spread evenly. How many rows are left on average?',
    answer: 4,
    tolerance: 0,
    explain: '80 × 0.05 = 4. If you asked for 10, more than half of the answer is missing.',
  },
  {
    type: 'choice',
    id: 'small-customer',
    question:
      'A table has 10,000 vectors and one customer owns 40 of them. What is the cheapest way to find that customer’s 10 nearest rows exactly?',
    options: [
      'Search the graph with a larger `ef`, then drop the other customers',
      'Find the 40 rows with an ordinary index on the customer and measure them all',
      'Walk the graph and keep only the rows of that customer',
    ],
    answer: 1,
    explain:
      '40 distances, and nothing is missed. Both graph searches have to go through thousands of other rows to collect these.',
  },
  {
    type: 'choice',
    id: 'two-prices',
    question:
      'A price changed last week. The assistant sometimes answers with the old one, and the web page shows only the new one. Where do you look first?',
    options: [
      'In the store, for rows of the old version that no sync deleted',
      'In the prompt, to ask the model for the current price',
      'In the embedding model, which may be too small',
    ],
    answer: 0,
    explain:
      'A sync that only inserts leaves the old text searchable. The model cannot tell which of two retrieved prices is current.',
  },
]);
