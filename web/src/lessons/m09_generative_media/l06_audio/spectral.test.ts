import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { match, notesAndClicks, resample, spectrogram, toDecibels } from './spectral';
import { toFloat } from './data';

const DATA = '../../../../public/data/m09_generative_media/l06_audio/';
const read = (name: string) => readFileSync(new URL(DATA + name, import.meta.url));

describe('spectrogram', () => {
  it('gives the same loudness as NumPy for the recorded sentence', () => {
    const check = JSON.parse(read('check.json').toString()).data;
    const { offset, byteLength } = JSON.parse(read('sounds.tensors.json').toString()).tensors
      .speech;
    const bytes = read('sounds.bin');
    const at = bytes.byteOffset + offset;
    const speech = toFloat(new Int16Array(bytes.buffer.slice(at, at + byteLength)));
    const s = spectrogram(speech, check.window, check.hop);
    const slice = s.values.subarray(check.slice * s.bins);
    check.loudness.forEach((v: number, k: number) => expect(slice[k]).toBeCloseTo(v, 3));
  });

  it('puts a 1,000 Hz tone where it belongs', () => {
    const tone = Float32Array.from({ length: 4096 }, (_, i) => Math.sin((2 * Math.PI * i) / 16));
    const { values, bins } = toDecibels(spectrogram(tone, 512, 512));
    const slice = [...values.subarray(4 * bins, 5 * bins)];
    expect(slice.indexOf(Math.max(...slice)) * (16_000 / 512)).toBe(1000);
  });

  it('a long window splits two close notes, a short one does not', () => {
    const sound = notesAndClicks(16_000, 16_000);
    const dip = (window: number) => {
      const { values, bins } = spectrogram(sound, window, 1600, 2048);
      const at = (hz: number) => values[2 * bins + Math.round((hz * 2048) / 16_000)]!;
      return at(1020) / at(1000); // halfway between the two notes
    };
    expect(dip(2048)).toBeLessThan(0.2);
    expect(dip(512)).toBeGreaterThan(0.5); // the piece opens here: one band
    expect(dip(128)).toBeGreaterThan(0.5);
  });
});

it('match reads off the amplitude of a tone', () => {
  const samples = Array.from(
    { length: 320 },
    (_, i) => 0.5 * Math.sin((2 * Math.PI * 300 * i) / 16_000),
  );
  expect(match(samples, 300, 16_000).strength).toBeCloseTo(0.5, 6);
  expect(match(samples, 650, 16_000).strength).toBeCloseTo(0, 6);
});

it('resampling keeps the duration', () => {
  expect(resample(new Float32Array(48_000), 48_000, 16_000)).toHaveLength(16_000);
});
