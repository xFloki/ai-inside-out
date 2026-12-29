/** Questions this lesson adds to the test at the end of module 14. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'stdout-of-a-server',
    question:
      'You turn a Java program into an MCP server over stdio. Where may its log messages go?',
    options: [
      'To `System.err`, because standard output carries the messages of the protocol',
      'To `System.out`, as long as each log message ends its line',
      'Nowhere: a server over stdio cannot log',
    ],
    answer: 0,
    explain:
      'The specification allows only protocol messages on standard output, and leaves standard error free for logs. Some clients skip a stray line, but nothing promises that.',
  },
  {
    type: 'choice',
    id: 'error-or-result',
    question:
      'A client calls your tool `findOrder` with a number that does not exist. What should the server send so that the model can correct the call?',
    options: [
      'A JSON-RPC `error` with a code',
      'A `result` with `isError: true` and a text that says what was wrong',
      'Nothing, so that the client tries again',
    ],
    answer: 1,
    explain:
      'The request was fine and the tool ran, so this is a result. Its text goes to the model. A JSON-RPC error is for requests the server cannot process at all.',
  },
  {
    type: 'choice',
    id: 'reflection-names',
    question:
      'A server builds its schemas by reflection, and clients see arguments called `arg0` and `arg1`. What is missing?',
    options: [
      'The compiler option `-parameters`',
      'A public constructor',
      'The annotation `@Override`',
    ],
    answer: 0,
    explain:
      'By default the compiler does not keep the names of method parameters, and reflection makes up `arg0`, `arg1`. With `-parameters` the real names are in the class file.',
  },
]);
