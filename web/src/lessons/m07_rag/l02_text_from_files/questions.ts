/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'fluent-and-wrong',
    question:
      'Your assistant answers from two-column PDF price lists. Its search finds the right page almost every time, yet it sometimes quotes a price that belongs to another product. What do you look at first?',
    options: [
      'The text of one of those pages, as it came out of the PDF, next to the page itself',
      'A larger embedding model, so that the search improves',
      'A larger language model, so that it reads better',
    ],
    answer: 0,
    explain:
      'The right page arrives, so the search is not the weak part. If the reader mixed the columns, the price and the product are already apart in the text, and a larger model gets the same mixed text.',
  },
  {
    type: 'number',
    id: 'count-broken-lines',
    question:
      'A page has two columns of 40 lines each, at the same heights. A reader goes straight across the page, from top to bottom. How many lines of the right column does it print before it reaches line 11 of the left column?',
    answer: 10,
    tolerance: 0,
    explain:
      'Going across, it prints left 1, right 1, left 2, right 2, and so on. Before left line 11 come the first 10 lines of each column, so 10 from the right one. In the correct order there would be none.',
  },
  {
    type: 'choice',
    id: 'hyphen-at-the-end',
    question:
      'A line of a PDF ends in "re-" and the next starts with "sign". A program that removes every hyphen at the end of a line joins them. When is the result wrong?',
    options: [
      'When the writer meant "re-sign", to sign again: it turns into "resign", to quit',
      'When the word was "resign", split to fit the column',
      'Never: a hyphen at the end of a line is always added by the layout',
    ],
    answer: 0,
    explain:
      'A hyphen that belongs to the word can also fall at the end of a line, and in the drawing the two look the same. Contracts are a bad place to find that out.',
  },
]);
