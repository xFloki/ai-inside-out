import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'parallel-writes',
    question:
      'Three nodes run in the same step, and each returns the key `sources` with a list of links. The key has no reducer. What should a careful engine do?',
    options: [
      'Refuse: it cannot know which list to keep',
      'Keep the list of the node that was added to the graph last',
      'Run the three nodes one after another, so each sees the previous list',
    ],
    answer: 0,
    explain:
      'Keeping one list silently loses the other two, and the graph says the nodes run together. With a reducer that joins lists, all three survive.',
  },
  {
    type: 'choice',
    id: 'email-node',
    question:
      'A node sends an email and then asks a model to log it. The model call fails, and the run is resumed from its last checkpoint. What happens to the email?',
    options: [
      'It is sent again, because the whole node runs again',
      'It is not sent again, because the checkpoint remembers it',
      'Nothing, because a failed run cannot be resumed',
    ],
    answer: 0,
    explain:
      'Checkpoints are saved between steps, not inside a node. The step failed, so the history ends before it. Splitting the node in two, or sending a key the mail service recognizes, avoids the second email.',
  },
]);
