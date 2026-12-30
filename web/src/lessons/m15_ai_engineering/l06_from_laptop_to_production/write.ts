/** The function the learner writes in this lesson: a stricter check of the order number. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const orderProblem: WriteSpec = {
  id: 'm15-l06-order-problem',
  question: 'Close the hole: write a check that also refuses the 99.',
  task: 'Return `None` if the order number is fine, and `"invented number"` if it is not. An order number has five digits and is in the message. No order number, `None`, is fine too.',
  starter: `
def order_problem(order, message):
    if order is not None and order not in message:
        return "invented number"
    return None
`,
  solution: `
def order_problem(order, message):
    if order is None:
        return None
    if len(order) == 5 and order.isdigit() and order in message:
        return None
    return "invented number"
`,
  hints: [
    'Deal with `None` first and return. After that, `order` is a text and you can ask for its length.',
    '`order.isdigit()` is true when every character is a digit. `len(order) == 5` and `order in message` are the other two conditions, and all three must hold.',
  ],
  calls: [
    'order_problem("58231", "Where is order 58231?")',
    'order_problem(None, "I forgot my password.")',
    'order_problem("99", "The download stays at 99 percent for hours.")',
    'order_problem("91827", "Can I pay for the board game in three parts?")',
    'order_problem("null", "My saved games are gone after the update.")',
    'order_problem("Where", "Where is my parcel?")',
  ],
  mistakes: [
    {
      code: `
def order_problem(order, message):
    if order is not None and order not in message:
        return "invented number"
    return None
`,
      say: 'This is still the old check. The 99 is in the message, so it passes. Ask for the five digits as well.',
    },
    {
      code: `
def order_problem(order, message):
    if order is not None and len(order) != 5:
        return "invented number"
    return None
`,
      say: 'The 99 is refused now, and the 91827 from the prompt gets through. Keep the old condition next to the new one.',
    },
    {
      code: `
def order_problem(order, message):
    if order is not None and (len(order) != 5 or order not in message):
        return "invented number"
    return None
`,
      say: 'Almost. “Where” has five characters and is in the message, but it is not a number. Ask for digits too.',
    },
  ],
  right:
    'On the recorded day, this check sends 8 more wrong answers to a person: 37 of the last 120 instead of 29. It still lets a gift card number through, because that has five digits and is in the message. A check finds what breaks a rule, not everything that is false.',
};
