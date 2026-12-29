/** Questions this lesson adds to the test at the end of module 13. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'quote-check-limits',
    question:
      'A server accepts a quote only if its words are in the document. Which mistake can still end up in the report?',
    options: [
      'A sentence that no document contains',
      'A real sentence that has nothing to do with the question',
      'A quote from a document that does not exist',
    ],
    answer: 1,
    explain:
      'The check proves that the words are there, not that they help. Whether a quote answers the question is a judgment, and plain code cannot make it.',
  },
  {
    type: 'order',
    id: 'one-tool-call',
    question: 'An agent saves a quote through an MCP server. Put the messages in order.',
    items: [
      'The model writes a call with a document id and a quote',
      'The loop sends `tools/call` to the server that owns the tool',
      'The server compares the quote with the document',
      'The result, accepted or refused, is added to the conversation',
      'The model reads the result and chooses its next call',
    ],
    explain:
      'The model never talks to a server. The loop carries each call out and each result back, so it is also the place to count, limit or refuse calls.',
  },
  {
    type: 'choice',
    id: 'same-search-again',
    question:
      'An agent sends the same search four times in a row and gets the same three results each time. What is the cheapest first step?',
    options: [
      'Raise the limit on the number of turns',
      'Refuse a repeated call in the loop, and say so in the result',
      'Return ten results instead of three',
    ],
    answer: 1,
    explain:
      'Comparing a call with the earlier ones takes one line and no model. The message tells the model that something has to change. It may not be enough, but more turns alone would only leave room for more repetitions.',
  },
]);
