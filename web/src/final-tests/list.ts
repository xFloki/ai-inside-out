/** The three final tests, as the course map and /tests/ list them. */
export interface FinalTestEntry {
  /** The key of its best score in progress.ts. The open problems have no score. */
  id?: string;
  path: string;
  title: string;
  about: string;
  note: string;
}

export const finalTests: FinalTestEntry[] = [
  {
    id: 'final/fundamentals',
    path: '/tests/fundamentals/',
    title: 'Fundamentals',
    about:
      'What learning is, how text becomes numbers, what attention does, and why a model says what it says. Each question puts an idea of the course into a situation that no lesson shows.',
    note: '20 questions, checked at the end',
  },
  {
    id: 'final/training',
    path: '/tests/training/',
    title: 'Training models',
    about:
      'Six real training runs with one thing wrong in each: read the curves and find it. Then the decisions around a run, from memory to splits to which checkpoint to keep.',
    note: '16 questions, checked at the end',
  },
  {
    path: '/tests/think/',
    title: 'Think it through yourself',
    about:
      'Open problems without a right answer to pick. You write what you would do, and then compare it with a worked answer. Nobody grades it.',
    note: '8 problems, about ten minutes each',
  },
];
