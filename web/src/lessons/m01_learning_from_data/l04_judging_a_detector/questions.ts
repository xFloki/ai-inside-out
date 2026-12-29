/** Questions this lesson adds to the test at the end of module 1. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'cheater-precision',
    question:
      'In a game with 10,000 players, 50 cheat. An anti-cheat bans 40 of the cheaters and 160 honest players. What percentage of its bans is right?',
    answer: 20,
    tolerance: 0.5,
    explain:
      'It bans 200 players and 40 of them cheat: 40 / 200 = 20%. Its accuracy is 98.3%, which hides that four of every five bans are unjust.',
  },
  {
    type: 'choice',
    id: 'which-threshold',
    question:
      'A detector gives an honest probability of a gas leak. A missed leak costs 99 times more than a needless visit. Above which probability do you send someone?',
    options: ['1%', '50%', '99%'],
    answer: 0,
    explain:
      'Send someone when p × 99 is more than (1 − p) × 1, which is when p is above 1 / (1 + 99) = 1%. The dearer a miss, the weaker the suspicion you act on.',
  },
  {
    type: 'choice',
    id: 'rarer-cases',
    question:
      'A detector of faulty parts moves to a better factory, where faults are ten times rarer. It works exactly as before on both kinds of parts. Which number gets worse?',
    options: [
      'The share of the faulty parts that it catches',
      'The share of its alarms that are right',
      'The share of the good parts that it stops',
    ],
    answer: 1,
    explain:
      'The other two look inside one kind of part, so its size does not matter. The alarms mix both kinds: with fewer faults to find, more of the alarms come from good parts.',
  },
]);
