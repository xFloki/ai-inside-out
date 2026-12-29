/**
 * The teacher beside the editor. It is not a language model: it is this file, plus the checks
 * and hints written for each exercise. It does three jobs here:
 *
 * - explainError: what a Python error means, and what usually causes it;
 * - javaHabits:   spots syntax from Java and similar languages before Python's message does;
 * - tellFrame:    says in one sentence what a line of the learner's code just did.
 *
 * Text may hold `backticks`, which the page sets as code.
 */
import type { Frame, PyError } from './python/python';

const minus = (text: string) => text.replace(/(^|[\s(,[*/+])-(?=\d|inf)/g, '$1−');

/** Habits from other languages that Python reads as something else, or not at all. */
export function javaHabits(code: string): string | null {
  const lines = code.split('\n').map((l) => l.replace(/#.*/, '').replace(/(["']).*?\1/g, '""'));
  const has = (pattern: RegExp) => lines.some((l) => pattern.test(l));
  if (has(/[\w\]](\+\+|--)\s*;?\s*$/)) return 'Python has no `++` or `--`. Write `i += 1` instead.';
  if (has(/\^/)) return 'In Python `^` is not a power, it works on bits. A square is `error ** 2`.';
  if (has(/&&|\|\|/)) return 'Python spells these out: `and`, `or`, `not`.';
  if (has(/^\s*(int|float|double|var|let|const|final)\s+\w+\s*=/))
    return 'Python needs no type or keyword before a new name. Write `total = 0`.';
  if (has(/^\s*(\/\/|\/\*)/)) return 'A comment in Python starts with `#`, not with `//`.';
  if (has(/\{\s*$|^\s*\}/))
    return 'Python has no braces. A line that ends in `:` opens a block, and the block is what is indented under it.';
  if (has(/\bMath\./)) return 'There is no `Math` here. A square is `x ** 2`.';
  return null;
}

/** What went wrong, in plain words. `step` is the step on screen. */
export function explainError(error: PyError, code: string, step: string): string {
  const { type, message, name, near, text = '' } = error;
  const elsewhere =
    error.step && error.step !== step
      ? `The problem is in your code of step ${error.step}, line ${error.line}. Go back to it with the steps above. `
      : '';
  return elsewhere + reason();

  function reason(): string {
    if (type === 'TooLong') {
      const names = Object.entries(error.names ?? {})
        .slice(0, 4)
        .map(([k, v]) => `\`${k}\` = ${minus(v)}`)
        .join(', ');
      return `I stopped your code: it had run 200,000 lines and was still going, so a loop probably never ends. It was at line ${error.line}${names ? `, with ${names}` : ''}. Which of those should change so that the loop stops?`;
    }
    if (type.endsWith('Error') && ['SyntaxError', 'IndentationError', 'TabError'].includes(type)) {
      const habit = javaHabits(code);
      if (habit) return habit;
      if (/expected ':'/.test(message))
        return 'Python wants a colon at the end of this line. Lines that open a block, such as `def`, `for` and `if`, end in `:`.';
      if (/expected an indented block/.test(message))
        return 'The line above opens a block, so the next line has to move four spaces to the right.';
      if (/unexpected indent/.test(message))
        return 'This line starts further to the right than the one above it, and nothing opened a block. Line them up.';
      if (/unindent does not match|inconsistent use of tabs/.test(message))
        return 'The spaces at the start of this line match no line above it. Python groups lines by their indentation, so lines of one block must start in the same column.';
      if (/was never closed/.test(message))
        return `A bracket is open and never closes: ${message}. Count the brackets on this line.`;
      if (/unmatched|does not match/.test(message))
        return `There is a closing bracket without its opening one: ${message}.`;
      if (/unterminated string/.test(message))
        return 'A text opens with a quote and never closes. Add the same quote at its end.';
      if (/invalid (non-printable )?character/.test(message))
        return `Python does not know one of the characters: ${message}. It often comes from pasted text, where a minus or a quote is a look-alike. Type it again.`;
      if (/cannot assign to|Maybe you meant '=='/.test(message))
        return `The name that gets the value goes on the left of \`=\`, and the calculation on the right. Python says: ${message}.`;
      if (/return.*outside function/.test(message))
        return 'This `return` is not inside the function. Move it four spaces to the right.';
      return `Python cannot read this line. It says: “${message}”. Look for a missing operator, such as \`w x\` where you mean \`w * x\`, or a missing bracket. Sometimes the slip is at the end of the line above.`;
    }
    if (type === 'UnboundLocalError')
      return `\`${name}\` is used before it has a value. Give it a first value above the loop, such as \`${name} = 0\`.`;
    if (type === 'NameError') {
      if (!error.step)
        return `I looked for something called \`${name}\` and it is not there. Keep that name in your code, because the page calls it.`;
      const other = near ? ` Did you mean \`${near}\`?` : ' Give it a value before you use it.';
      if (name === 'np' || name === 'numpy' || name === 'math')
        return `\`${name}\` is not loaded here, and you do not need it: plain Python is enough here.`;
      return `Nothing here is called \`${name}\`.${other}`;
    }
    if (type === 'TypeError') {
      if (/NoneType/.test(message))
        return /not callable/.test(message)
          ? 'You are calling something that is not a function.'
          : /\.get\([^(),]+\)/.test(text)
            ? 'The name is not in the dictionary yet, so `.get(name)` gives `None`. Say what to use instead: `.get(name, 0)`.'
            : `Something on this line is \`None\`, which is what a function gives back when it has no \`return\`. Check that each function you call here ends in one.`;
      const missing = message.match(/(\w+)\(\) missing .*: (.*)/);
      if (missing)
        return `\`${missing[1]}\` needs more numbers than it got. Missing: ${missing[2].replaceAll("'", '`')}.`;
      const takes = message.match(/(\w+)\(\) takes (\d+) positional arguments? but (\d+)/);
      if (takes)
        return `\`${takes[1]}\` takes ${takes[2]} values, and it got ${takes[3]}. Compare the call with the \`def\` line.`;
      if (/for \^/.test(message)) return javaHabits(code) ?? message;
      if (/'dict' object is not callable/.test(message))
        return 'You use a dictionary where Python needs a function. Did you mean its `.get`, as in `scores.get`?';
      if (/not callable/.test(message))
        return `You are calling a number as if it were a function. Python reads \`2(x + 1)\` as a call; a product needs its \`*\`: \`2 * (x + 1)\`.`;
      if (/'list'|'tuple'/.test(message) && !/\bxs\b|\bys\b/.test(code))
        return `One side holds several values, a list or a pair, and the other a single one. Take out the value you need first. Python says: ${message}.`;
      if (/'list'|'tuple'/.test(message))
        return `You are doing math with a whole list. Inside the loop, use the single values \`x\` and \`y\`, not \`xs\` and \`ys\`. Python says: ${message}.`;
      if (/cannot unpack/.test(message))
        return `The left side has more than one name, and the right side gives a single value. Python says: ${message}.`;
      return `Two things on this line do not fit together. Python says: ${message}.`;
    }
    if (type === 'ValueError' && /unpack/.test(message))
      return `The number of names on the left is not the number of values on the right. Python says: ${message}.`;
    if (type === 'ZeroDivisionError')
      return 'This line divides by zero. Look at what is below the `/`.';
    if (type === 'KeyError')
      return `The dictionary has nothing under ${message || 'this name'} yet. \`d.get(key, 0)\` gives 0 in that case; \`d[key]\` stops the program.`;
    if (type === 'IndexError')
      return 'This position does not exist in the list. Python counts from 0, so the last of three is number 2.';
    if (type === 'OverflowError')
      return 'A number grew past the largest one Python can hold here. In training that means the steps are too large, or go uphill.';
    if (type === 'RecursionError')
      return 'This function calls itself without an end. Call the one from the earlier step instead.';
    if (type === 'ModuleNotFoundError')
      return 'Only plain Python is loaded on this page, and it is enough here. Remove the `import`.';
    if (type === 'AttributeError') return `This value has no such part. Python says: ${message}.`;
    return `Python stopped here${text ? '' : ' while calling your function'}. It says: ${type}${message ? `, ${message}` : ''}.`;
  }
}

const OPS: Record<string, [string, string]> = {
  Add: ['Adds', 'to'],
  Sub: ['Takes', 'from'],
  Mult: ['Multiplies', 'by'],
  Div: ['Divides', 'by'],
};

/** One sentence for a line that ran: "Adds `(-2) ** 2` to `total`, which goes from 1 to 5." */
export function tellFrame(frame: Frame): string {
  const { kind, names, filled, result, before, op, done, shown = {} } = frame;
  const list = (frame.place ? [frame.place] : names).map((n) => `\`${n}\``).join(' and ');
  if (result === undefined && kind !== 'If' && kind !== 'While' && kind !== 'Expr')
    return 'This line did not finish.';
  const out = minus(result ?? '');
  switch (kind) {
    case 'Assign': {
      if (filled === result || filled === `(${result})`) return `${list} is now ${out}.`;
      return `Works out \`${filled}\` and keeps ${out} in ${list}.`;
    }
    case 'AugAssign': {
      const change = `${list} goes from ${minus(before ?? '')} to ${out}.`;
      const [verb, word] = OPS[op ?? ''] ?? [];
      if (!verb) return change;
      return op === 'Add' || op === 'Sub'
        ? `${verb} \`${filled}\` ${word} ${list}: ${change}`
        : `${verb} ${list} ${word} \`${filled}\`: ${change}`;
    }
    case 'For':
      return done
        ? 'Nothing left to take, so the loop ends here.'
        : `Takes the next one: ${names.map((n) => `\`${n}\` is ${minus(shown[n] ?? out)}`).join(' and ')}.`;
    case 'Return':
      return !filled || filled === result
        ? `The answer is ${out}. The function ends here.`
        : `Works out \`${filled}\` and gives it back: the answer is ${out}.`;
    case 'If':
    case 'While':
      return `Asks whether \`${filled}\`${result ? `: ${result}` : ''}.`;
    default:
      return filled.startsWith('print') ? 'Prints.' : `Runs \`${filled}\`.`;
  }
}
