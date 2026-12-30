/** The programs of /build/, in the order the landing page lists them. */
interface Program {
  path: string;
  title: string;
  about: string;
}

const programs: Program[] = [
  {
    path: '/build/gradient-descent/',
    title: 'Write gradient descent yourself',
    about: 'A line finds its own way through the points. The place to start.',
  },
  {
    path: '/build/ghost-driver/',
    title: 'Teach a ghost to drive like you',
    about: 'You drive one lap, your code learns from it, and then come the sheep.',
  },
  {
    path: '/build/dungeon/',
    title: 'A dungeon that builds itself',
    about: 'Play maps made by rules or learned from a drawing, and measured before you come in.',
  },
  {
    path: '/build/bank-statement/',
    title: 'Teach your bank statement to sort itself',
    about: 'It learns from your answers, and you can use it on your own expenses.',
  },
  {
    path: '/build/grpo/',
    title: 'Write GRPO yourself',
    about: 'You decide what a small language model gets paid for. It takes you at your word.',
  },
];

const pages = Object.keys(import.meta.glob('/src/pages/build/*.astro'));

export const buildList = programs.filter(({ path }) =>
  pages.includes(`/src/pages${path.slice(0, -1)}.astro`),
);
