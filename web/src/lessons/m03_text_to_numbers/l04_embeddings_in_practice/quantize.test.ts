import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { fmtBytes, fromInt8, toBit, toInt8 } from './quantize';
import { LESSON, type TradeoffFile } from './data';

const file = JSON.parse(readFileSync(`public/data/${LESSON}/tradeoff.json`, 'utf8'))
  .data as TradeoffFile;

describe('quantization of one number', () => {
  it('gives the int8 codes and bits that compress.py exported', () => {
    const s = file.sample_vector;
    s.float32.forEach((v, i) => {
      // The exported values are rounded to 4 digits, so a code may move by one step.
      expect(Math.abs(toInt8(v, s.low[i], s.high[i]) - s.int8[i])).toBeLessThanOrEqual(1);
      expect(toBit(v)).toBe(s.binary[i]);
    });
  });

  it('covers the range and clips outside it', () => {
    expect(toInt8(-1, -1, 1)).toBe(-128);
    expect(toInt8(1, -1, 1)).toBe(127);
    expect(toInt8(5, -1, 1)).toBe(127);
  });

  it('loses at most half a step on the way back', () => {
    for (let v = -0.15; v <= 0.22; v += 0.013) {
      const back = fromInt8(toInt8(v, -0.15, 0.22), -0.15, 0.22);
      expect(Math.abs(back - v)).toBeLessThanOrEqual(0.37 / 255 / 2 + 1e-9);
    }
  });

  it('prints sizes in decimal units', () => {
    expect(fmtBytes(48)).toBe('48 bytes');
    expect(fmtBytes(1536 * 1e8)).toBe('154 GB');
    expect(fmtBytes(48 * 1e8)).toBe('4.8 GB');
  });
});
