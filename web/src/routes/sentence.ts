/** Server only: the "it" example of GPT-2 attention, read from the lesson's export. */
import fs from 'node:fs';
import path from 'node:path';

declare const process: { cwd(): string };

interface Export {
  data: {
    sentences: { id: string; tokens: string[]; next: { token: string; prob: number }[] }[];
    presets: { id: string; sentence: string; source: number; target: number; weight: number }[];
  };
}

export function loadSentence() {
  const file = 'm04_transformer/l01_attention_intuition/sentences.json';
  const full = ['public/data', 'web/public/data']
    .map((root) => path.resolve(process.cwd(), root, file))
    .find((candidate) => fs.existsSync(candidate));
  if (!full)
    throw new Error(`The routes need web/public/data/${file}. Run that lesson's export.py.`);
  const { data } = JSON.parse(fs.readFileSync(full, 'utf8')) as Export;
  const preset = data.presets.find((p) => p.id === 'pronoun');
  const sentence = data.sentences.find((s) => s.id === preset?.sentence);
  if (!preset || !sentence) throw new Error(`The routes expect the "pronoun" preset in ${file}.`);
  // Token 0 is the start marker GPT-2 needs; the picture shows the words only.
  return {
    tokens: sentence.tokens.slice(1),
    source: preset.source - 1,
    target: preset.target - 1,
    weight: preset.weight,
    next: sentence.next.slice(0, 4),
  };
}
