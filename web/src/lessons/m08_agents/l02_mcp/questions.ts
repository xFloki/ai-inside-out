/** Questions this lesson adds to the test at the end of its module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'how-many-clients',
    question: 'A code editor is connected to four MCP servers. How many MCP clients does it run?',
    answer: 4,
    tolerance: 0.001,
    explain:
      'A client holds the connection to one server, so there is one per server. The editor itself is the single host.',
  },
  {
    type: 'choice',
    id: 'where-error-goes',
    question:
      'A server has a `book_room` tool, and the room is already taken. How should the server report it?',
    options: [
      'As a JSON-RPC error',
      'As a normal result with `isError: true` and the reason',
      'By not answering',
    ],
    answer: 1,
    explain:
      'The request was valid and the tool ran, so it gets a result. The reason is for the model, which can offer another room.',
  },
  {
    type: 'choice',
    id: 'who-decides',
    question:
      'A server offers a document, and the application, not the model, chooses when to put it in the context. Which kind of thing is it?',
    options: ['A tool', 'A resource', 'A prompt'],
    answer: 1,
    explain: 'Tools are chosen by the model, resources by the application and prompts by the user.',
  },
]);
