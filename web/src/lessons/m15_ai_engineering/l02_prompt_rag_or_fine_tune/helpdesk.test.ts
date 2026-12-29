import { describe, expect, it } from 'vitest';
import { findReply, replyText, variantOf, verdictOf, type HelpDesk, type Reply } from './helpdesk';

const reply = (over: Partial<Reply>): Reply => ({
  fact: 'late',
  wording: 'question',
  retrieved: [],
  output: '{"topic": "rentals", "reply": "5 dollars an hour."}',
  right: true,
  wrong: false,
  format: true,
  prompt_tokens: 90,
  ...over,
});

describe('verdictOf', () => {
  it('names right, made-up and declined answers', () => {
    expect(verdictOf(reply({}))).toBe('right');
    expect(verdictOf(reply({ right: false, wrong: true }))).toBe('wrong');
    expect(verdictOf(reply({ right: false, wrong: false }))).toBe('declined');
  });
});

describe('replyText', () => {
  it('reads the reply out of the house format, and keeps anything else as it is', () => {
    expect(replyText(reply({}))).toBe('5 dollars an hour.');
    expect(replyText(reply({ format: false, output: 'Sure!' }))).toBe('Sure!');
  });
});

describe('findReply', () => {
  it('picks the row for a method, fact and wording, before or after the change', () => {
    const before = reply({ wording: 'paraphrase' });
    const after = reply({ wording: 'paraphrase', output: 'new' });
    const data = {
      replies: { rag: [reply({}), before] },
      changed_replies: { rag: [after] },
    } as unknown as HelpDesk;
    expect(findReply(data, 'rag', 'late', 'paraphrase', false)).toBe(before);
    expect(findReply(data, 'rag', 'late', 'paraphrase', true)).toBe(after);
    expect(findReply(data, 'prompt', 'late', 'question', true)).toBeUndefined();
  });
});

describe('variantOf', () => {
  it('switches only the fine-tuned methods to the careful weights', () => {
    expect(variantOf('fine_tune', true)).toBe('careful_fine_tune');
    expect(variantOf('fine_tune_rag', true)).toBe('careful_fine_tune_rag');
    expect(variantOf('rag', true)).toBe('rag');
    expect(variantOf('fine_tune', false)).toBe('fine_tune');
  });
});
