/**
 * Runs the one line of Python that the learner writes: an expression over `words`, `finished`,
 * `customer` and `PRICES`. It is a small part of Python (numbers, strings, lists, comparisons,
 * and / or / not, if-else, comprehensions, a few functions), never handed to the browser's own
 * eval. Checked against real Python in reward-code.test.ts, with check.json.
 */
export type Value = number | boolean | string | Value[] | { [key: string]: string };
export type Scope = Record<string, Value>;

/** A mistake in the learner's line, in words for the learner. */
export class CodeError extends Error {}

type Node = (scope: Scope) => Value;
interface Token {
  type: 'number' | 'string' | 'name' | 'op' | 'end';
  text: string;
}

const WORD_OPS = new Set(['and', 'or', 'not', 'in', 'if', 'else', 'for', 'True', 'False']);

function tokenize(code: string): Token[] {
  const tokens: Token[] = [];
  const pattern =
    /\s+|(\d+\.?\d*|\.\d+)|("[^"\n]*"|'[^'\n]*')|([A-Za-z_]\w*)|(\*\*|\/\/|==|!=|<=|>=|[-+*/%<>()[\],.:])|(.)/gy;
  for (const m of code.matchAll(pattern)) {
    if (m[1]) tokens.push({ type: 'number', text: m[1] });
    else if (m[2]) tokens.push({ type: 'string', text: m[2].slice(1, -1) });
    else if (m[3]) tokens.push({ type: WORD_OPS.has(m[3]) ? 'op' : 'name', text: m[3] });
    else if (m[4]) tokens.push({ type: 'op', text: m[4] });
    else if (m[5] === '=')
      throw new CodeError('One = gives a name to a value. To compare, use ==.');
    else if (m[5] === '"' || m[5] === "'")
      throw new CodeError('A text is missing its closing quote.');
    else if (m[5]) throw new CodeError(`"${m[5]}" does not belong in this line.`);
  }
  return [...tokens, { type: 'end', text: 'the end of the line' }];
}

const isList = (v: Value): v is Value[] => Array.isArray(v);
const isNumber = (v: Value): v is number | boolean =>
  typeof v === 'number' || typeof v === 'boolean';

export function typeName(v: Value): string {
  if (typeof v === 'boolean') return 'True or False';
  if (typeof v === 'number') return 'a number';
  if (typeof v === 'string') return 'a text';
  return isList(v) ? 'a list' : 'a dictionary';
}

function truthy(v: Value): boolean {
  if (typeof v === 'object') return (isList(v) ? v.length : Object.keys(v).length) > 0;
  return Boolean(v);
}

function same(a: Value, b: Value): boolean {
  if (isNumber(a) && isNumber(b)) return Number(a) === Number(b);
  if (isList(a) && isList(b)) return a.length === b.length && a.every((x, i) => same(x, b[i]));
  return a === b;
}

function items(v: Value, what: string): Value[] {
  if (isList(v)) return v;
  if (typeof v === 'string') return [...v];
  if (typeof v === 'object') return Object.keys(v);
  throw new CodeError(`${what} needs a list or a text, and got ${typeName(v)}.`);
}

function contains(all: Value, one: Value): boolean {
  if (typeof all === 'string') {
    if (typeof one !== 'string') throw new CodeError('Only a text can be in a text.');
    return all.includes(one);
  }
  return items(all, 'in').some((x) => same(x, one));
}

function num(v: Value, op: string): number {
  if (!isNumber(v)) throw new CodeError(`${op} needs numbers, and got ${typeName(v)}.`);
  return Number(v);
}

function arithmetic(op: string, a: Value, b: Value): Value {
  if (op === '+' && typeof a === 'string' && typeof b === 'string') return a + b;
  if (op === '+' && isList(a) && isList(b)) return [...a, ...b];
  const x = num(a, op);
  const y = num(b, op);
  if ('/ // %'.split(' ').includes(op) && y === 0) throw new CodeError('This divides by zero.');
  if (op === '+') return x + y;
  if (op === '-') return x - y;
  if (op === '*') return x * y;
  if (op === '/') return x / y;
  if (op === '//') return Math.floor(x / y);
  if (op === '**') return x ** y;
  return x - y * Math.floor(x / y);
}

function compare(op: string, a: Value, b: Value): boolean {
  if (op === '==') return same(a, b);
  if (op === '!=') return !same(a, b);
  if (op === 'in') return contains(b, a);
  if (op === 'not in') return !contains(b, a);
  if (typeof a === 'string' && typeof b === 'string') {
    return op === '<' ? a < b : op === '<=' ? a <= b : op === '>' ? a > b : a >= b;
  }
  const x = num(a, op);
  const y = num(b, op);
  return op === '<' ? x < y : op === '<=' ? x <= y : op === '>' ? x > y : x >= y;
}

const FUNCTIONS: Record<string, (args: Value[]) => Value> = {
  len: ([v]) => items(v, 'len()').length,
  sum: ([v]) => items(v, 'sum()').reduce((a: number, x) => a + num(x, 'sum()'), 0),
  min: (args) => extreme('min', args),
  max: (args) => extreme('max', args),
  abs: ([v]) => Math.abs(num(v, 'abs()')),
  set: ([v]) => unique(items(v, 'set()')),
  list: ([v]) => [...items(v, 'list()')],
  any: ([v]) => items(v, 'any()').some(truthy),
  all: ([v]) => items(v, 'all()').every(truthy),
  int: ([v]) => toNumber(v, 'int()', Math.trunc),
  float: ([v]) => toNumber(v, 'float()', (x) => x),
  bool: ([v]) => truthy(v),
};

function toNumber(v: Value, name: string, round: (x: number) => number): number {
  if (isNumber(v)) return round(Number(v));
  if (typeof v === 'string' && /^\s*-?\d+\s*$/.test(v)) return Number(v);
  throw new CodeError(`${name} cannot read ${typeof v === 'string' ? `"${v}"` : typeName(v)}.`);
}

function unique(list: Value[]): Value[] {
  return list.filter((x, i) => list.findIndex((y) => same(x, y)) === i);
}

function extreme(name: 'min' | 'max', args: Value[]): Value {
  const list = args.length === 1 ? items(args[0], `${name}()`) : args;
  if (list.length === 0) throw new CodeError(`${name}() of an empty list has no answer.`);
  const values = list.map((x) => num(x, `${name}()`));
  return name === 'min' ? Math.min(...values) : Math.max(...values);
}

function method(target: Value, name: string, args: Value[]): Value {
  if (name === 'count') {
    if (typeof target === 'string' && typeof args[0] === 'string') {
      return args[0] === '' ? target.length + 1 : target.split(args[0]).length - 1;
    }
    if (isList(target)) return target.filter((x) => same(x, args[0])).length;
  }
  if (name === 'join' && typeof target === 'string') {
    return items(args[0], 'join()')
      .map((x) => {
        if (typeof x !== 'string') throw new CodeError('join() needs a list of texts.');
        return x;
      })
      .join(target);
  }
  if (typeof target === 'object' && !isList(target)) {
    if (name === 'values') return Object.values(target);
    if (name === 'keys') return Object.keys(target);
  }
  throw new CodeError(`${typeName(target)} has no .${name}() here.`);
}

/** Turns the line into a function of its names. Throws CodeError when it does not read as Python. */
export function compile(code: string, names: readonly string[]): (scope: Scope) => Value {
  const tokens = tokenize(code.trim().replace(/^return\b/, ''));
  let at = 0;
  const known = new Set(names);

  const peek = (text: string) => tokens[at].type === 'op' && tokens[at].text === text;
  const take = (text: string) => peek(text) && Boolean(++at);
  function need(text: string) {
    if (!take(text)) throw new CodeError(`I expected ${text} before ${shown(tokens[at])}.`);
  }
  const shown = (t: Token) => (t.type === 'end' ? t.text : `"${t.text}"`);

  function expression(): Node {
    const value = or();
    if (!take('if')) return value;
    const test = or();
    need('else');
    const other = expression();
    return (s) => (truthy(test(s)) ? value(s) : other(s));
  }
  function or(): Node {
    let left = and();
    while (take('or')) {
      const [a, b] = [left, and()];
      left = (s) => {
        const x = a(s);
        return truthy(x) ? x : b(s);
      };
    }
    return left;
  }
  function and(): Node {
    let left = not();
    while (take('and')) {
      const [a, b] = [left, not()];
      left = (s) => {
        const x = a(s);
        return truthy(x) ? b(s) : x;
      };
    }
    return left;
  }
  function not(): Node {
    if (!take('not')) return comparison();
    const value = not();
    return (s) => !truthy(value(s));
  }
  function operator(): string | null {
    for (const op of ['==', '!=', '<=', '>=', '<', '>', 'in']) if (take(op)) return op;
    if (peek('not') && tokens[at + 1].text === 'in') {
      at += 2;
      return 'not in';
    }
    return null;
  }
  function comparison(): Node {
    const first = add();
    const rest: [string, Node][] = [];
    for (let op = operator(); op; op = operator()) rest.push([op, add()]);
    if (rest.length === 0) return first;
    return (s) => {
      let left = first(s);
      for (const [op, node] of rest) {
        const right = node(s);
        if (!compare(op, left, right)) return false;
        left = right;
      }
      return true;
    };
  }
  function chain(ops: string[], part: () => Node): Node {
    let left = part();
    for (let op = ops.find(take); op; op = ops.find(take)) {
      const [a, b, o] = [left, part(), op];
      left = (s) => arithmetic(o, a(s), b(s));
    }
    return left;
  }
  const add = () => chain(['+', '-'], multiply);
  const multiply = () => chain(['*', '//', '/', '%'], unary);
  function unary(): Node {
    if (take('-')) {
      const value = unary();
      return (s) => -num(value(s), '-');
    }
    const base = postfix();
    if (!take('**')) return base;
    const power = unary();
    return (s) => arithmetic('**', base(s), power(s));
  }
  /** The inside of a call or of [ ]: a list of values, or `value for name in list if test`. */
  function values(close: string): { nodes: Node[]; loop?: Node } {
    if (take(close)) return { nodes: [] };
    const from = at;
    // A comprehension uses its name before it says what it is, so look for the `for` first.
    let depth = 0;
    let name = '';
    for (let i = at; tokens[i].type !== 'end'; i++) {
      const t = tokens[i];
      if (t.type !== 'op') continue;
      if ('(['.includes(t.text)) depth++;
      if (')]'.includes(t.text) && depth-- === 0) break;
      if (t.text === 'for' && depth === 0) {
        name = tokens[i + 1].type === 'name' ? tokens[i + 1].text : '';
        break;
      }
    }
    at = from;
    const isNew = name !== '' && !known.has(name);
    if (isNew) known.add(name);
    const first = expression();
    if (take('for')) {
      if (!name) throw new CodeError('After for comes a name.');
      at++;
      need('in');
      const list = or();
      const tests: Node[] = [];
      while (take('if')) tests.push(or());
      need(close);
      if (isNew) known.delete(name);
      const loop: Node = (s) =>
        items(list(s), 'for')
          .map((x) => ({ ...s, [name]: x }))
          .filter((inner) => tests.every((test) => truthy(test(inner))))
          .map(first);
      return { nodes: [], loop };
    }
    const nodes = [first];
    while (take(',') && !peek(close)) nodes.push(expression());
    need(close);
    return { nodes };
  }
  function postfix(): Node {
    let node = atom();
    for (;;) {
      const target = node;
      if (take('.')) {
        const name = tokens[at++];
        if (name.type !== 'name')
          throw new CodeError('After a dot comes a name, such as .count("gold").');
        need('(');
        const { nodes, loop } = values(')');
        node = (s) => method(target(s), name.text, loop ? [loop(s)] : nodes.map((n) => n(s)));
      } else if (take('[')) {
        const from = peek(':') ? null : expression();
        if (take(':')) {
          const to = peek(']') ? null : expression();
          need(']');
          node = (s) => {
            const v = target(s);
            const [a, b] = [from, to].map((n) => (n ? num(n(s), '[ ]') : undefined));
            if (typeof v === 'string') return v.slice(a ?? 0, b);
            return items(v, '[ ]').slice(a ?? 0, b);
          };
        } else {
          need(']');
          node = (s) => index(target(s), from!(s));
        }
      } else return node;
    }
  }
  function atom(): Node {
    const t = tokens[at++];
    if (t.type === 'number') return () => Number(t.text);
    if (t.type === 'string') return () => t.text;
    if (t.type === 'op' && (t.text === 'True' || t.text === 'False'))
      return () => t.text === 'True';
    if (t.type === 'op' && t.text === '(') {
      const { nodes, loop } = values(')');
      if (loop) return loop;
      if (nodes.length !== 1) return (s) => nodes.map((n) => n(s));
      return nodes[0];
    }
    if (t.type === 'op' && t.text === '[') {
      const { nodes, loop } = values(']');
      return loop ?? ((s) => nodes.map((n) => n(s)));
    }
    if (t.type === 'name') {
      if (take('(')) {
        const call = Object.hasOwn(FUNCTIONS, t.text) ? FUNCTIONS[t.text] : null;
        if (!call) throw new CodeError(`There is no function ${t.text}() here.`);
        const { nodes, loop } = values(')');
        if (!loop && nodes.length === 0) throw new CodeError(`${t.text}() needs something inside.`);
        return (s) => call(loop ? [loop(s)] : nodes.map((n) => n(s)));
      }
      if (!known.has(t.text)) {
        throw new CodeError(
          `I do not know the name ${t.text}. If you mean the word, put it in quotes: "${t.text}".`,
        );
      }
      return (s) => s[t.text];
    }
    throw new CodeError(
      t.type === 'end' ? 'The line stops too early.' : `I did not expect ${shown(t)} here.`,
    );
  }

  const root = expression();
  if (tokens[at].type !== 'end') throw new CodeError(`I did not expect ${shown(tokens[at])} here.`);
  return root;
}

function index(target: Value, key: Value): Value {
  if (typeof target === 'object' && !isList(target)) {
    if (typeof key === 'string' && Object.hasOwn(target, key)) return target[key];
    throw new CodeError(
      `The dictionary has no ${typeof key === 'string' ? `"${key}"` : 'such key'}.`,
    );
  }
  const list = typeof target === 'string' ? [...target] : target;
  if (!isList(list)) throw new CodeError(`${typeName(target)} cannot be used with [ ].`);
  const i = num(key, '[ ]');
  const value = list[i < 0 ? list.length + i : i];
  if (value === undefined) {
    throw new CodeError(`The list has ${list.length} entries, so [${i}] does not exist.`);
  }
  return value;
}

export const NAMES = ['words', 'finished', 'customer', 'PRICES'] as const;

/** The learner's line as a reward. It must give a number, or True or False (1 or 0). */
export function compileReward(code: string, prices: Record<string, string>) {
  const run = compile(code, NAMES);
  return (words: string[], finished: boolean, customer: string): number => {
    const value = run({ words, finished, customer, PRICES: prices });
    if (!isNumber(value)) {
      throw new CodeError(`A reward is a number, and this line gives ${typeName(value)}.`);
    }
    if (!Number.isFinite(Number(value))) throw new CodeError('This number is too large.');
    return Number(value);
  };
}
