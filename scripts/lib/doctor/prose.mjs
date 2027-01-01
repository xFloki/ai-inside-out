// Rules for text: spelling, voice and leftover placeholders. Used for pages, READMEs and code.

import { isFinished } from './page-file.mjs';
import { error, scan, warn } from './report.mjs';

// American spelling, so prose matches identifiers and papers (`tokenizer`, `normalize`, `color`).
const BRITISH_STEMS =
  `tokenis normalis regularis quantis optimis generalis visualis initialis parallelis
  vectoris summaris memoris minimis maximis organis recognis standardis specialis randomis penalis
  linearis discretis factoris categoris characteris realis utilis customis serialis synchronis
  prioritis binaris diagonalis orthogonalis marginalis`.split(/\s+/);
const BRITISH_WORDS = {
  colour: 'color',
  colours: 'colors',
  coloured: 'colored',
  behaviour: 'behavior',
  behaviours: 'behaviors',
  neighbour: 'neighbor',
  neighbours: 'neighbors',
  neighbouring: 'neighboring',
  neighbourhood: 'neighborhood',
  favour: 'favor',
  favourite: 'favorite',
  centre: 'center',
  centres: 'centers',
  centred: 'centered',
  labelled: 'labeled',
  labelling: 'labeling',
  modelling: 'modeling',
  modelled: 'modeled',
  maths: 'math',
  grey: 'gray',
  licence: 'license',
  analyse: 'analyze',
  analysed: 'analyzed',
  analysing: 'analyzing',
  emphasise: 'emphasize',
  emphasised: 'emphasized',
  artefact: 'artifact',
  artefacts: 'artifacts',
  catalogue: 'catalog',
  whilst: 'while',
  learnt: 'learned',
  travelling: 'traveling',
  cancelled: 'canceled',
  programme: 'program',
  defence: 'defense',
  fulfil: 'fulfill',
};
const SPELLING = new RegExp(
  `\\b(?:(${BRITISH_STEMS.join('|')})(e|ed|es|er|ers|ing|ation|ations|able)|(${Object.keys(BRITISH_WORDS).join('|')}))\\b`,
  'gi',
);
const HYPE =
  /\b(revolutionary|game-?chang(?:er|ing)|mind-?blowing|magical(?:ly)?|obviously|trivially|seamless(?:ly)?|supercharge[sd]?|unleash(?:es|ed)?|cutting-edge|blazing(?:ly)?|delve[sd]?|effortless(?:ly)?)\b/gi;

/** MDX body with code fences, math, imports, JSX tags and expressions blanked out (line count kept). */
export function proseOf(body) {
  const blank = (s) => s.replace(/[^\n]/g, ' ');
  return body
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, blank)
    .replace(/\$\$[\s\S]*?\$\$/g, blank)
    .replace(/^(import|export)\s[^\n]*$/gm, blank)
    .replace(/\{\/\*[\s\S]*?\*\/\}/g, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/<\/?[A-Za-z][^<>]*?(\{[^{}]*(\{[^{}]*\}[^{}]*)*\}[^<>]*?)*\/?>/g, blank)
    .replace(/\$[^$\n]+\$/g, blank)
    .replace(/`[^`\n]*`/g, (s) => s.replace(/[^`\n]/g, 'x').replace(/x+/, 'code'))
    .replace(/\]\([^)\n]*\)/g, (s) => blank(s));
}

export function countWords(body) {
  return (proseOf(body).match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) ?? []).length;
}

/** Markdown with code fences, inline code, HTML comments and link targets blanked out. */
export function plainProse(text) {
  const blank = (m) => m.replace(/[^\n]/g, ' ');
  return text
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/`[^`\n]*`/g, blank)
    .replace(/\]\([^)\n]*\)/g, blank)
    .replace(/https?:\/\/\S+/g, blank);
}

/** One finding per file that still has scaffolder placeholders. An error once the lesson is finished. */
export function checkScaffoldTodos(id, file, text) {
  const lines = [];
  scan(text, /TODO\(scaffold\)/g, 'scaffold-todo', (match, line) => lines.push(line));
  if (lines.length === 0) return;
  const count =
    lines.length === 1
      ? 'A TODO(scaffold) placeholder is'
      : `${lines.length} TODO(scaffold) placeholders are`;
  (isFinished(id) ? error : warn)(
    'scaffold-todo',
    id,
    file,
    lines[0],
    `${count} still here (line${lines.length === 1 ? '' : 's'} ${lines.join(', ')}).`,
    'Replace each one with real content. The scaffolder leaves these markers so that nothing generic ships; a lesson cannot be marked ready while one remains.',
  );
}

/** Spelling and voice checks on prose that has already had code and markup blanked out. */
export function checkProse(id, file, prose, firstLine = 1) {
  const finished = isFinished(id);
  const misspelled = new Map();
  scan(prose, SPELLING, 'spelling', (match, line) => {
    const word = match[0];
    const american = match[3]
      ? BRITISH_WORDS[match[3].toLowerCase()]
      : `${match[1].slice(0, -1)}z${match[2]}`;
    if (!misspelled.has(word.toLowerCase()))
      misspelled.set(word.toLowerCase(), { word, american, line: firstLine + line - 1 });
  });
  if (misspelled.size) {
    const list = [...misspelled.values()]
      .map(({ word, american, line }) => `${word} → ${american} (line ${line})`)
      .join(', ');
    (finished ? error : warn)(
      'spelling',
      id,
      file,
      [...misspelled.values()][0].line,
      `British spelling: ${list}.`,
      'The course uses American spelling everywhere, so prose matches identifiers and papers (tokenizer, normalize, color). See docs/WRITING.md.',
    );
  }
  scan(prose, HYPE, 'voice', (match, line) => {
    warn(
      'voice',
      id,
      file,
      firstLine + line - 1,
      `Hype word "${match[0]}".`,
      'Say what it does, with a number if you have one. See "Voice" in docs/WRITING.md.',
    );
  });
  const shouts = [];
  scan(prose, /[\p{L}\p{N})]!(?=\s|$)/gmu, 'voice', (match, line) =>
    shouts.push(firstLine + line - 1),
  );
  if (shouts.length)
    warn(
      'voice',
      id,
      file,
      shouts[0],
      `Exclamation mark${shouts.length === 1 ? '' : 's'} in prose (line${shouts.length === 1 ? '' : 's'} ${shouts.join(', ')}).`,
      'The course voice is calm and direct. Use a full stop.',
    );
  const emoji = [];
  scan(prose, /\p{Extended_Pictographic}\uFE0F?/gu, 'voice', (match, line) => {
    if (!/[©®™↔↗↘✓✗★☆]/u.test(match[0])) emoji.push(firstLine + line - 1);
  });
  if (emoji.length)
    warn(
      'voice',
      id,
      file,
      emoji[0],
      `Emoji in prose (line${emoji.length === 1 ? '' : 's'} ${[...new Set(emoji)].join(', ')}).`,
      'Remove them. Meaning is carried by words and by the data palette.',
    );
}
