/** The function the learner writes in this lesson: the rotation inside RoPE. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const rotate: WriteSpec = {
  id: 'm04-l03-write-rotate',
  question: 'Write `rotate`, the only thing RoPE does to a pair of numbers.',
  task: 'Turn the arrow `(x, y)` counterclockwise by `angle`. The new x is `x · cos − y · sin`, and the new y is `x · sin + y · cos`.',
  given: 'import math',
  starter: `
def rotate(pair, angle):
    x, y = pair
    return [x, y]
`,
  solution: `
def rotate(pair, angle):
    x, y = pair
    cos, sin = math.cos(angle), math.sin(angle)
    return [x * cos - y * sin, x * sin + y * cos]
`,
  hints: [
    'Get the two numbers first: `cos, sin = math.cos(angle), math.sin(angle)`.',
    'Now write the two formulas inside the list you return, both with the old `x` and the old `y`.',
  ],
  calls: ['rotate([1, 0], math.pi / 2)', 'rotate([3, 4], 0)', 'rotate([1, 2], 1)'],
  mistakes: [
    {
      code: `
def rotate(pair, angle):
    x, y = pair
    c, s = math.cos(angle), math.sin(angle)
    return [x * c + y * s, y * c - x * s]
`,
      say: 'Your arrow turns clockwise. The minus belongs in the new x: `x * cos - y * sin`.',
    },
    {
      code: `
def rotate(pair, angle):
    x, y = pair
    x = x * math.cos(angle) - y * math.sin(angle)
    y = x * math.sin(angle) + y * math.cos(angle)
    return [x, y]
`,
      say: 'The second line uses the new `x`, which the first line has just replaced. Work both out from the old values, and keep them only afterwards.',
    },
    {
      code: `
def rotate(pair, angle):
    x, y = pair
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [x * c - y * s, x * s + y * c]
`,
      say: 'The angle is already in radians, which is what `math.cos` and `math.sin` expect. Leave out the conversion.',
    },
  ],
  right: 'The arrow points somewhere else and is as long as before. An angle of 0 changes nothing.',
  after: {
    code: `
query, key = [1.0, 0.5], [0.8, 1.2]

def score(at_query, at_key):
    q, k = rotate(query, 0.3 * at_query), rotate(key, 0.3 * at_key)
    return q[0] * k[0] + q[1] * k[1]

for at_query, at_key in [(3, 0), (8, 5), (103, 100), (8, 4), (8, 1)]:
    apart = at_query - at_key
    print(f"{at_query:3} and {at_key:3}, {apart} apart: {score(at_query, at_key):6.3f}")
`,
    say: 'Now turn a query and a key by 0.3 radians per position and score them. The first three pairs are 3 apart, and they get the same score wherever they are:',
  },
};
