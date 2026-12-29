import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, type TensorManifest } from '@core/data';
import {
  CELLS,
  hiddenColumns,
  influenceShares,
  meanLoss,
  reach,
  stillCounting,
  type Fading,
  type Models,
} from './sequences';

const DATA = new URL('../../../../public/data/m02_neural_networks/l06_sequences/', import.meta.url);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;
function tensors(name: string) {
  const manifest = JSON.parse(
    readFileSync(new URL(`${name}.tensors.json`, DATA), 'utf8'),
  ) as TensorManifest;
  const bytes = readFileSync(new URL(`${name}.bin`, DATA));
  return parseTensors(
    manifest,
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  );
}

const models = read<Models>('models.json');
const fading = read<Fading>('fading.json');
const hidden = tensors('hidden');
const influence = tensors('influence');

describe('influenceShares', () => {
  it('scales a row by its largest value and ignores characters not read yet', () => {
    // 3 characters, 2 predictions: rows [1, 0, 0] and [0.5, 2, 0].
    const g = [1, 0, 0, 0.5, 2, 0];
    expect(influenceShares(g, 3, 0)).toEqual([1]);
    expect(influenceShares(g, 3, 1)).toEqual([0.25, 1]);
  });

  it('counts the characters that still matter', () => {
    expect(stillCounting([0.01, 0.09, 0.1, 0.5, 1])).toBe(3);
    expect(stillCounting([0.01, 0.09, 0.1, 0.5, 1], 0.5)).toBe(2);
  });

  it('on the exported lines, the last characters read matter most', () => {
    models.presets.forEach((preset, index) => {
      const t = preset.length - 2;
      const first: Record<string, number> = {};
      for (const cell of CELLS) {
        const g = influence[`${cell}/${index}`];
        expect(g.shape).toEqual([preset.length - 1, preset.length]);
        const shares = influenceShares(g.data, preset.length, t);
        expect(shares).toHaveLength(t + 1);
        expect(Math.max(...shares)).toBeCloseTo(1, 6);
        expect(shares.indexOf(Math.max(...shares))).toBeGreaterThanOrEqual(t - 3);
        first[cell] = shares[0];
      }
      // By the end of a line the first character is gone from the RNN and the GRU.
      // The LSTM still feels it: the page says so.
      expect(first.rnn).toBeLessThan(0.001);
      expect(first.gru).toBeLessThan(0.001);
      expect(first.lstm).toBeGreaterThan(0.05);
    });
  });
});

describe('hiddenColumns', () => {
  it('turns T rows of states into one row per unit and blanks what is not read yet', () => {
    // 2 characters, 3 units, scale 10.
    const h = [10, -10, 5, 0, 10, -5];
    expect(hiddenColumns(h, 2, 3, 1, 10)).toEqual([
      [1, 0],
      [-1, 1],
      [0.5, -0.5],
    ]);
    const first = hiddenColumns(h, 2, 3, 0, 10);
    expect(first[0][0]).toBe(1);
    expect(first[0][1]).toBeNaN();
  });

  it('reads the exported states: 64 units, every value between -1 and 1', () => {
    const preset = models.presets[0];
    for (const cell of CELLS) {
      const h = hidden[`${cell}/0`];
      expect(h.shape).toEqual([preset.length, models.hidden_size]);
      const rows = hiddenColumns(h.data, preset.length, models.hidden_size, preset.length - 1);
      expect(rows).toHaveLength(64);
      expect(rows.flat().every((value) => value >= -1 && value <= 1)).toBe(true);
    }
  });

  it('the space unit of each model flips after the spaces of a line it never trained on', () => {
    const preset = models.presets[0];
    for (const cell of CELLS) {
      const info = models.cells[cell].space_unit;
      const h = hidden[`${cell}/0`];
      const row = hiddenColumns(h.data, preset.length, models.hidden_size, preset.length - 1)[
        info.unit
      ];
      const mean = (pick: boolean) => {
        const values = row.filter((_, t) => (preset.text[t] === ' ') === pick);
        return values.reduce((a, b) => a + b, 0) / values.length;
      };
      expect(Math.sign(mean(true))).toBe(Math.sign(info.mean_after_space));
      expect(Math.sign(mean(false))).toBe(Math.sign(info.mean_elsewhere));
      expect(Math.abs(info.correlation)).toBeGreaterThan(0.5);
    }
  });
});

describe('meanLoss', () => {
  it('is the average of -log p', () => {
    expect(meanLoss([1, 1], 1)).toBeCloseTo(0, 12);
    expect(meanLoss([0.5, 0.25], 0)).toBeCloseTo(Math.log(2), 12);
    expect(meanLoss([0.5, 0.25], 1)).toBeCloseTo((Math.log(2) + Math.log(4)) / 2, 12);
    expect(meanLoss([0.5, 0.25], 9)).toBeCloseTo((Math.log(2) + Math.log(4)) / 2, 12);
  });
});

describe('reach', () => {
  it('finds the first distance under a share', () => {
    expect(reach([1, 0.5, 0.2, 0.05], 0.1)).toBe(3);
    expect(reach([1, 0.5], 0.1)).toBeNull();
  });

  it('the LSTM reaches further back than the plain RNN', () => {
    const rnn = reach(fading.rnn, 0.001);
    const lstm = reach(fading.lstm, 0.001);
    expect(rnn).not.toBeNull();
    expect(lstm).not.toBeNull();
    expect(lstm!).toBeGreaterThan(rnn! + 5);
  });
});
