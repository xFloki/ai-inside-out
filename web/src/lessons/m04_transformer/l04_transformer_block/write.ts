/** The function the learner writes in this lesson: the two lines of a transformer block. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const block: WriteSpec = {
  id: 'm04-l04-write-block',
  question: 'Repair `block`: its parts must add to the stream, not replace it.',
  task: 'Here `x` is a list of tokens, and each token is a list of numbers. `norm`, `attention` and `mlp` are functions that take such a list and give back another one.',
  given: `
def add(a, b):
    """Adds two lists of tokens, number by number."""
    return [[x + y for x, y in zip(s, t)] for s, t in zip(a, b)]

# Simple parts to try your block with
def zeros(x):  return [[0 for n in token] for token in x]
def ones(x):   return [[1 for n in token] for token in x]
def same(x):   return x
def double(x): return [[2 * n for n in token] for token in x]
`,
  starter: `
def block(x, norm, attention, mlp):
    x = attention(norm(x))
    x = mlp(norm(x))
    return x
`,
  solution: `
def block(x, norm, attention, mlp):
    x = add(x, attention(norm(x)))
    x = add(x, mlp(norm(x)))
    return x
`,
  hints: [
    'In the formula it is `x + attention(norm(x))`. Lists have no such `+`, so use `add`.',
    'The first line becomes `x = add(x, attention(norm(x)))`. The second one has the same shape.',
  ],
  calls: [
    'block([[1, 2]], double, zeros, zeros)',
    'block([[1, 2]], double, ones, zeros)',
    'block([[1, 2]], double, ones, same)',
  ],
  mistakes: [
    {
      code: `
def block(x, norm, attention, mlp):
    x = attention(norm(x))
    x = mlp(norm(x))
    return x
`,
      say: 'Each part still replaces the stream. In the first call both parts write zeros, and the input is gone: it should come out as it went in.',
    },
    {
      code: `
def block(x, norm, attention, mlp):
    return add(add(x, attention(norm(x))), mlp(norm(x)))
`,
      say: 'The MLP reads the stream from before attention, so it never sees what attention brought. Store the first sum in `x`, then use that `x` in the second line.',
    },
    {
      code: `
def block(x, norm, attention, mlp):
    x = add(x, attention(x))
    return add(x, mlp(x))
`,
      say: 'The additions are right, but the parts read the stream without `norm`. Give them `norm(x)`.',
    },
    {
      code: `
def block(x, norm, attention, mlp):
    x = norm(add(x, attention(x)))
    return norm(add(x, mlp(x)))
`,
      say: 'You put the norm on the stream itself, after the addition, as the original transformer did in 2017. In a GPT the norm sits in front of each part, and the stream stays untouched.',
    },
    {
      code: `
def block(x, norm, attention, mlp):
    x = add(x, attention(norm(x)))
    return mlp(norm(x))
`,
      say: 'Attention adds now, but the MLP still replaces everything. Its line needs an `add` too.',
    },
  ],
  right:
    'A part that writes zeros leaves the stream as it was, and the MLP reads what attention has just added.',
  after: {
    code: `
def quiet(x):
    return [[0.01 * number for number in token] for token in x]

def replacing(x):
    return quiet(quiet(x))

x = y = [[0.8, -1.5, 0.3]]
for _ in range(12):
    x = block(x, lambda t: t, quiet, quiet)
    y = replacing(y)
print("goes in  ", [0.8, -1.5, 0.3])
print("adding   ", [round(n, 3) for n in x[0]])
print("replacing", [round(n, 3) + 0.0 for n in y[0]])
`,
    say: 'Stack 12 blocks whose parts write only 1% of what they read, and leave the norm out to keep it simple. With your additions the input is still there at the end. If the parts replace it, nothing is left:',
  },
};
