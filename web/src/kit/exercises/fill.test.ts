import { describe, expect, it } from 'vitest';
import {
  blankContext,
  blankWidth,
  commentMarker,
  fillIn,
  fillProblem,
  matchesAnswer,
  normalizeAnswer,
  parseFill,
  tidyCode,
} from './fill';

const LOOP = `
    for step in range(100):
        dw, db = gradients(w, b, x, y)  # the slope of the loss
        w = {{1}}
        b = b - learning_rate * {{2}}
`;

describe('normalizeAnswer', () => {
  it('trims and collapses whitespace', () => {
    expect(normalizeAnswer('  not   x ')).toBe('not x');
    expect(normalizeAnswer('a\tif  b\n else c')).toBe('a if b else c');
  });

  it('drops spaces around operators, commas and brackets', () => {
    expect(normalizeAnswer('w - lr * dw')).toBe('w-lr*dw');
    expect(normalizeAnswer('w-lr*dw')).toBe('w-lr*dw');
    expect(normalizeAnswer('f( x , y )')).toBe('f(x,y)');
    expect(normalizeAnswer('x [ 0 ] ** 2')).toBe('x[0]**2');
    expect(normalizeAnswer('a <= b')).toBe('a<=b');
    expect(normalizeAnswer('a - -b')).toBe('a--b');
  });

  it('keeps the space between two words', () => {
    expect(normalizeAnswer('not x')).not.toBe(normalizeAnswer('notx'));
    expect(normalizeAnswer('for x in xs')).toBe('for x in xs');
  });

  it('is case-sensitive', () => {
    expect(normalizeAnswer('True')).not.toBe(normalizeAnswer('true'));
  });

  it('leaves the inside of a string literal alone', () => {
    expect(normalizeAnswer('", ".join( xs )')).toBe('", ".join(xs)');
    expect(normalizeAnswer('"a  -  b"')).toBe('"a  -  b"');
  });

  it('treats single and double quotes as the same', () => {
    expect(normalizeAnswer("d['loss']")).toBe('d["loss"]');
    expect(normalizeAnswer('\'say "hi"\'')).toBe('\'say "hi"\'');
  });

  it('copes with an unterminated quote', () => {
    expect(normalizeAnswer("it's  x")).toBe("it's x");
  });
});

describe('matchesAnswer', () => {
  const accept = ['w - learning_rate * dw', 'w - dw * learning_rate'];

  it('accepts every listed variant, however it is spaced', () => {
    expect(matchesAnswer('w - learning_rate * dw', accept)).toBe(true);
    expect(matchesAnswer('w-learning_rate*dw', accept)).toBe(true);
    expect(matchesAnswer('  w  -  dw*learning_rate ', accept)).toBe(true);
  });

  it('rejects what is not listed', () => {
    expect(matchesAnswer('w + learning_rate * dw', accept)).toBe(false);
    expect(matchesAnswer('W - learning_rate * dw', accept)).toBe(false);
    expect(matchesAnswer('w - learning_rate * db', accept)).toBe(false);
    expect(matchesAnswer('w - (learning_rate * dw)', accept)).toBe(false);
  });

  it('ignores one pair of parentheses around a whole expression', () => {
    expect(matchesAnswer('(outcome - values[position])', ['outcome - values[position]'])).toBe(
      true,
    );
    expect(matchesAnswer('(a + b) * (c + d)', ['a + b) * (c + d'])).toBe(false);
    expect(matchesAnswer('(n,)', ['n,'])).toBe(false);
    expect(matchesAnswer('(n,)', ['(n,)'])).toBe(true);
    expect(matchesAnswer('(a - b)', ['(a - b)'])).toBe(true);
    expect(matchesAnswer('a - b', ['(a - b)'])).toBe(false);
  });

  it('never accepts an empty field', () => {
    expect(matchesAnswer('', accept)).toBe(false);
    expect(matchesAnswer('   ', ['', 'x'])).toBe(false);
  });

  it('compares number literals of the same type by value', () => {
    expect(matchesAnswer('0.10', ['0.1'])).toBe(true);
    expect(matchesAnswer('.1', ['0.1'])).toBe(true);
    expect(matchesAnswer('1e-1', ['0.1'])).toBe(true);
    expect(matchesAnswer('- 0.5', ['-0.5'])).toBe(true);
    expect(matchesAnswer('1_000', ['1000'])).toBe(true);
    expect(matchesAnswer('0.2', ['0.1'])).toBe(false);
  });

  it('does not mix integers and floats', () => {
    expect(matchesAnswer('50.0', ['50'])).toBe(false);
    expect(matchesAnswer('50', ['50.0'])).toBe(false);
    expect(matchesAnswer('50', ['50'])).toBe(true);
  });

  it('does not read identifiers as numbers', () => {
    expect(matchesAnswer('e1', ['e1'])).toBe(true);
    expect(matchesAnswer('1e', ['1'])).toBe(false);
    expect(matchesAnswer('x1', ['1'])).toBe(false);
  });
});

describe('parseFill', () => {
  it('splits lines into text, blanks and comments', () => {
    const lines = parseFill(LOOP);
    expect(lines).toHaveLength(4);
    expect(lines[0]).toEqual([{ kind: 'text', text: 'for step in range(100):' }]);
    expect(lines[1]).toEqual([
      { kind: 'text', text: '    dw, db = gradients(w, b, x, y)  ' },
      { kind: 'comment', text: '# the slope of the loss' },
    ]);
    expect(lines[2]).toEqual([
      { kind: 'text', text: '    w = ' },
      { kind: 'blank', index: 0 },
    ]);
    expect(lines[3]).toEqual([
      { kind: 'text', text: '    b = b - learning_rate * ' },
      { kind: 'blank', index: 1 },
    ]);
  });

  it('keeps empty lines inside the code', () => {
    expect(parseFill('a = 1\n\nb = {{1}}')).toEqual([
      [{ kind: 'text', text: 'a = 1' }],
      [],
      [
        { kind: 'text', text: 'b = ' },
        { kind: 'blank', index: 0 },
      ],
    ]);
  });

  it('does not start a comment inside a string', () => {
    expect(parseFill('print("# not a comment", {{1}})  # a comment')).toEqual([
      [
        { kind: 'text', text: 'print("# not a comment", ' },
        { kind: 'blank', index: 0 },
        { kind: 'text', text: ')  ' },
        { kind: 'comment', text: '# a comment' },
      ],
    ]);
  });

  it('uses the comment marker of the language', () => {
    expect(commentMarker('Python')).toBe('#');
    expect(commentMarker('ts')).toBe('//');
    expect(commentMarker('text')).toBeNull();
    expect(parseFill('const n = {{1}}; // count', 'js')[0].at(-1)).toEqual({
      kind: 'comment',
      text: '// count',
    });
    expect(parseFill('a # b', 'text')).toEqual([[{ kind: 'text', text: 'a # b' }]]);
  });

  it('leaves f-string braces alone', () => {
    expect(parseFill('print(f"{{x}} {w:.2f}")')).toEqual([
      [{ kind: 'text', text: 'print(f"{{x}} {w:.2f}")' }],
    ]);
  });
});

describe('tidyCode and fillIn', () => {
  it('removes the shared indentation and the empty lines at both ends', () => {
    expect(tidyCode('\n\n    a\n      b\n\n    c\n  \n')).toBe('a\n  b\n\nc');
  });

  it('writes the values into the code', () => {
    expect(fillIn('w = {{1}}\nb = b - lr * {{2}}', ['w - lr * dw', 'db'])).toBe(
      'w = w - lr * dw\nb = b - lr * db',
    );
    expect(fillIn('x = {{1}}', [])).toBe('x = ');
  });
});

describe('fillProblem', () => {
  const two = [{ accept: ['a'] }, { accept: ['b'] }];

  it('accepts a well-formed exercise', () => {
    expect(fillProblem(LOOP, two)).toBeNull();
  });

  it('reports a blank that is missing, repeated or out of range', () => {
    expect(fillProblem('x = {{1}}', two)).toMatch(/\{\{2\}\} is missing/);
    expect(fillProblem('x = {{1}} + {{1}} + {{2}}', two)).toMatch(/\{\{1\}\} appears 2 times/);
    expect(fillProblem('x = {{1}} + {{2}} + {{3}}', two)).toMatch(/\{\{3\}\}/);
    expect(fillProblem('x = {{1}}  # {{2}}', two)).toMatch(/\{\{2\}\} is missing/);
  });

  it('reports a blank nobody can get right', () => {
    expect(fillProblem('x = {{1}}', [{ accept: [] }])).toMatch(/no accepted answer/);
    expect(fillProblem('x = {{1}}', [{ accept: ['  '] }])).toMatch(/no accepted answer/);
    expect(fillProblem('x = 1', [])).toMatch(/empty/);
  });
});

describe('blankWidth', () => {
  it('is the longest accepted answer plus two, unless given', () => {
    expect(blankWidth({ accept: ['db', 'd_b'] })).toBe(5);
    expect(blankWidth({ accept: ['db'], width: 12 })).toBe(12);
  });
});

describe('blankContext', () => {
  it('shows the line of the blank without its comment', () => {
    const lines = parseFill('    w = {{1}}  # update\n    b = b - lr * {{2}}');
    expect(blankContext(lines, 0)).toBe('w = ___');
    expect(blankContext(lines, 1)).toBe('b = b - lr * ___');
  });

  it('draws the other blanks of the line as blanks too', () => {
    const lines = parseFill('w, b = {{1}}, {{2}}');
    expect(blankContext(lines, 0)).toBe('w, b = ___, ___');
    expect(blankContext(lines, 1)).toBe('w, b = ___, ___');
  });

  it('shortens a long line around the blank', () => {
    const lines = parseFill('result = some_function(first_argument, {{1}}, another_argument)');
    const context = blankContext(lines, 0, 24);
    expect(context).toContain('___');
    expect(context.length).toBeLessThanOrEqual(27);
    expect(context.startsWith('…')).toBe(true);
    expect(context.endsWith('…')).toBe(true);
  });
});
