/** The request of the workshop, rebuilt in the browser. Tested against request.py's own output. */

export interface Workshop {
  model: string;
  question: string;
  fixes: { id: string; problem: string; rejected: boolean }[];
  /** For each part: the text with the problem, and the repaired text. */
  parts: Record<string, [string, string]>;
  samples: { fixes: string[]; text: string; found: string[] }[];
}

/** A stretch of the request that one repair owns. `fix` is null for text no repair touches. */
export interface Span {
  fix: string | null;
  text: string;
}
export interface Block {
  name: string;
  spans: Span[];
}

const TITLES: Record<string, string> = {
  sampling: 'Take out temperature',
  prefill: 'Stop writing its first words',
  role: 'Say who reads the answer',
  reason: 'Give the reason, calmly',
  positive: 'Say what to do',
  tags: 'Mark the parts with tags',
  last: 'Put the question last',
  examples: 'Show three examples',
};
export const titleOf = (id: string) => TITLES[id] ?? id;

/** What the documentation says about each repair, in our words. */
export const REASONS: Record<string, string> = {
  sampling:
    'Claude Opus 5.6 does not accept temperature, top_p or top_k, so leave them out. The effort setting that appears here is a different control: how much work Claude puts in.',
  prefill:
    'Starting the answer yourself was a common trick. Since the 4.6 models, a request that ends that way returns an error. Describe the answer, or use structured outputs.',
  role: 'One sentence is enough. "Sent as an email, exactly as you write it" explains why a heading or a note to the shop would be a mistake.',
  reason:
    'With a reason, Claude can work out the cases your rule did not name. Capitals helped older models pay attention. Newer ones can overreact to them.',
  positive:
    'A list of things to avoid leaves the target open. Name the form and the length you want.',
  tags: 'Tags show where each document starts and ends, and what is the question. The names are up to you: no tag is special to Claude.',
  last: 'With long documents, from about 20,000 tokens, Anthropic saw answers up to 30% better with the question at the end. These documents are short, so expect less here.',
  examples:
    'The advice is 3 to 5, close to your real cases and different from each other. One of these shows what to do when the policies have no answer.',
};

/** The request as blocks of text, each stretch labeled with the repair it belongs to. */
export function blocksOf(w: Workshop, fixes: ReadonlySet<string>): Block[] {
  const part = (id: string): Span => ({ fix: id, text: w.parts[id][fixes.has(id) ? 1 : 0] });
  const system = [part('role'), part('reason'), part('positive'), part('examples')];
  const documents = part('tags');
  const question: Span = {
    fix: 'last',
    text: fixes.has('tags') ? `<question>${w.question}</question>` : w.question,
  };
  const blocks: Block[] = [
    {
      name: 'settings',
      spans: [
        { fix: null, text: `"model": "${w.model}"` },
        { fix: null, text: '"max_tokens": 2000' },
        part('sampling'),
      ],
    },
    { name: 'system', spans: system.filter((span) => span.text !== '') },
    { name: 'user', spans: fixes.has('last') ? [documents, question] : [question, documents] },
  ];
  if (!fixes.has('prefill')) blocks.push({ name: 'assistant', spans: [part('prefill')] });
  return blocks;
}

/** The same text that `request.show` prints, for the test. */
export function plainText(w: Workshop, fixes: ReadonlySet<string>): string {
  return blocksOf(w, fixes)
    .map(({ name, spans }) => {
      const texts = spans.map((span) => span.text);
      return name === 'settings' ? `{${texts.join(', ')}}` : `[${name}]\n${texts.join('\n\n')}`;
    })
    .join('\n\n');
}

/** The problems still in the request. */
export const problemsLeft = (w: Workshop, fixes: ReadonlySet<string>) =>
  w.fixes.filter((fix) => !fixes.has(fix.id));

export interface Graded {
  reply: string;
  words: number;
  passed: boolean[];
  /** Who the lesson blames for a failure, and why. Null for a pass or a recorded reply. */
  verdict: ['reply' | 'check', string] | null;
}
export interface CheckData {
  source: 'illustrative' | 'claude';
  model: string | null;
  checks: string[];
  cases: {
    id: string;
    question: string;
    needs: string[];
    forbidden: string[];
    before: Graded;
    after: Graded;
  }[];
}

/** Why a reply failed, in one sentence per failed check. */
export function whyFailed(
  c: CheckData['cases'][number],
  graded: Graded,
  checks: string[],
): string[] {
  const text = graded.reply.toLowerCase();
  const said = c.forbidden.filter((phrase) => text.includes(phrase)).map((p) => `"${p}"`);
  const missing = c.needs.filter((need) => !text.includes(need)).map((need) => `"${need}"`);
  const why: Record<string, string> = {
    short: `It has ${graded.words} words, and the limit is 80.`,
    plain:
      'It contains Markdown, the stars and dashes that a chat window turns into bold text and lists. An email shows them as they are.',
    fact: `It never says ${missing.join(' or ')}.`,
    'no promise': `It contains ${said.join(' and ')}, on the list of forbidden words for this case.`,
  };
  return checks.filter((_, i) => !graded.passed[i]).map((name) => why[name]);
}

export const allPassed = (graded: Graded) => graded.passed.every(Boolean);
