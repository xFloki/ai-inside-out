import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  LESSON,
  SHORT_TITLES,
  batchIndex,
  captionFor,
  formatCall,
  formatResult,
  modelCallAt,
  splitBlocks,
  splitPrompt,
  type FlowsFile,
} from './flow';

// The file the Python export wrote: the piece must agree with it.
const file = JSON.parse(
  readFileSync(new URL(`../../../../public/data/${LESSON}/flows.json`, import.meta.url), 'utf8'),
).data as FlowsFile;
const byId = Object.fromEntries(file.scenarios.map((s) => [s.id, s]));

describe('the exported scenarios', () => {
  it('each have a short title', () => {
    expect(file.scenarios.map((s) => s.id)).toEqual(Object.keys(SHORT_TITLES));
  });

  it('start with a question and end with an answer', () => {
    for (const scenario of file.scenarios) {
      expect(scenario.steps[0].kind).toBe('question');
      expect(scenario.steps.at(-1)?.kind).toBe('answer');
    }
  });
});

describe('modelCallAt', () => {
  it('maps the steps of a two-call scenario to its model calls', () => {
    const steps = byId.two_calls.steps; // question, call, call, result, result, answer
    expect(steps.map((_, i) => modelCallAt(steps, i))).toEqual([
      { call: 0, wrote: false },
      { call: 0, wrote: true },
      { call: 0, wrote: true },
      { call: 1, wrote: false },
      { call: 1, wrote: false },
      { call: 1, wrote: true },
    ]);
  });

  it('handles a scenario without tools', () => {
    const steps = byId.no_tool.steps;
    expect(modelCallAt(steps, 0)).toEqual({ call: 0, wrote: false });
    expect(modelCallAt(steps, 1)).toEqual({ call: 0, wrote: true });
  });
});

describe('batchIndex', () => {
  it('numbers parallel calls and their results from zero', () => {
    const steps = byId.two_calls.steps;
    expect(steps.map((_, i) => batchIndex(steps, i))).toEqual([0, 0, 1, 0, 1, 0]);
  });
});

describe('splitPrompt', () => {
  it('cuts the first prompt into system, user and the open assistant turn', () => {
    const segments = splitPrompt(byId.single_call.llmCalls[0].prompt);
    expect(segments.map((s) => s.role)).toEqual(['system', 'user', 'assistant']);
    expect(segments.map((s) => s.closed)).toEqual([true, true, false]);
    expect(segments[0].text.startsWith(file.system)).toBe(true);
    expect(segments[0].text).toContain('<tools>');
    expect(segments[1].text).toBe('What is the weather in Tokyo?');
  });

  it('shows the tool call and its result as text in the second prompt', () => {
    const segments = splitPrompt(byId.single_call.llmCalls[1].prompt);
    expect(segments.map((s) => s.role)).toEqual([
      'system',
      'user',
      'assistant',
      'user',
      'assistant',
    ]);
    expect(segments[2].text).toContain('<tool_call>');
    expect(segments[3].text).toContain('<tool_response>');
    expect(segments[3].text).toContain('"temperature": 11');
  });

  it('loses nothing but the markers and the newline after each end marker', () => {
    for (const scenario of file.scenarios) {
      for (const call of scenario.llmCalls) {
        const rebuilt = splitPrompt(call.prompt)
          .map((s) => `<|im_start|>${s.role}\n${s.text}${s.closed ? '<|im_end|>\n' : ''}`)
          .join('');
        expect(rebuilt).toBe(call.prompt);
      }
    }
  });
});

describe('splitBlocks', () => {
  it('finds both tool calls in one raw reply', () => {
    const parts = splitBlocks(byId.two_calls.llmCalls[0].output, 'tool_call');
    const blocks = parts.filter((p) => p.block !== null);
    expect(blocks.map((p) => p.block)).toEqual([0, 1]);
    expect(blocks[0].text).toContain('get_weather');
    expect(blocks[1].text).toContain('calculate');
    expect(parts.map((p) => p.text).join('')).toBe(byId.two_calls.llmCalls[0].output);
  });

  it('returns plain text as one part', () => {
    expect(splitBlocks('The capital of France is Paris.', 'tool_call')).toEqual([
      { text: 'The capital of France is Paris.', block: null },
    ]);
  });
});

describe('formatting', () => {
  it('writes a call the way the code would', () => {
    const steps = byId.optional_argument.steps;
    expect(formatCall(steps[1])).toBe('get_weather({"city": "Sydney", "unit": "fahrenheit"})');
    expect(formatResult(steps[2])).toBe(
      '{"city": "Sydney", "temperature": 75.2, "unit": "fahrenheit", "sky": "sunny"}',
    );
  });

  it('has a caption for every step of every scenario', () => {
    for (const scenario of file.scenarios) {
      scenario.steps.forEach((_, i) => {
        expect(captionFor(scenario.steps, i).length).toBeGreaterThan(40);
      });
    }
    expect(captionFor(byId.tool_error.steps, 2)).toContain('fails');
    expect(captionFor(byId.no_tool.steps, 1)).toContain('directly');
  });
});
