/** The function the learner writes in this lesson: the loop that writes text. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const generate: WriteSpec = {
  id: 'm04-l05-write-generate',
  question: 'Write `generate`, the loop that makes a GPT write.',
  task: '`model(context)` gives back the next token. Ask it `n` times and keep every answer. The model can read `window` tokens at most, so show it only the last ones.',
  starter: `
def generate(model, tokens, n, window):
    for _ in range(n):
        next_token = model(tokens)

    return tokens
`,
  solution: `
def generate(model, tokens, n, window):
    for _ in range(n):
        next_token = model(tokens[-window:])
        tokens = tokens + [next_token]
    return tokens
`,
  hints: [
    'Two things are missing. The new token has to go at the end of `tokens`, or the model sees the same text every time.',
    'The last `window` items of a list are `tokens[-window:]`. Give that to the model, and keep the whole list yourself.',
  ],
  given: `
def last_digit(context):
    """A stand-in for the model: adds up what it sees."""
    return sum(context) % 10
`,
  calls: [
    'generate(last_digit, [1, 2], 3, 8)',
    'generate(last_digit, [1, 2, 3, 4], 3, 2)',
    'generate(last_digit, [7], 0, 4)',
  ],
  mistakes: [
    {
      code: `
def generate(model, tokens, n, window):
    for _ in range(n):
        tokens = tokens + [model(tokens)]
    return tokens
`,
      say: 'It writes, but the model reads the whole text every time. The GPT of this lesson has no position for token `window + 1`. Show it `tokens[-window:]`.',
    },
    {
      code: `
def generate(model, tokens, n, window):
    for _ in range(n):
        tokens = tokens + [model(tokens[:window])]
    return tokens
`,
      say: 'You show the model the first tokens of the text, so it stops noticing what it writes. You need the last ones: `tokens[-window:]`.',
    },
    {
      code: `
def generate(model, tokens, n, window):
    for _ in range(n):
        tokens = tokens[-window:]
        tokens = tokens + [model(tokens)]
    return tokens
`,
      say: 'The model sees the right tokens, but the beginning of the text is lost. Cut only what you give to the model, not `tokens` itself.',
    },
    {
      code: `
def generate(model, tokens, n, window):
    new = []
    for _ in range(n):
        new.append(model((tokens + new)[-window:]))
    return new
`,
      say: 'Only the new tokens come back. Return the prompt too, with the new tokens after it.',
    },
  ],
  right: 'That is the whole loop: ask for one token, add it to the text, and ask again.',
  after: {
    code: `
import random

text = """First Citizen:
Before we proceed any further, hear me speak.

All:
Speak, speak.

First Citizen:
You are all resolved rather to die than to famish?

All:
Resolved. resolved.

First Citizen:
First, you know Caius Marcius is chief enemy to the people.
"""
follows = {}
for i in range(len(text) - 2):
    follows.setdefault(text[i:i + 2], []).append(text[i + 2])
random.seed(4)

def table(context):
    return random.choice(follows.get("".join(context), [" "]))

print("".join(generate(table, list("Fi"), 160, 2)))
`,
    say: 'Your loop does not care which model it gets. Here it runs a tiny one: a table of what followed every two characters in the opening lines of Coriolanus, a play by Shakespeare:',
  },
  limit:
    'The GPT of this lesson does not run here. It is written in PyTorch, which does not exist for Python in the browser. The lab at the top runs its trained weights in JavaScript, and to train it you need the code on your own computer: see “Train it yourself” below.',
};
