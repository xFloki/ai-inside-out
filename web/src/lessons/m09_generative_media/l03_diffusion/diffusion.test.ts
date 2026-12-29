import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, type TensorManifest } from '@core/data';
import {
  SamplingRun,
  cloudDistance,
  denoiserFrom,
  gaussianPoints,
  guessClean,
  pSampleStep,
  predictNoise,
  qSample,
  respace,
  type Schedules,
} from './diffusion';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m09_generative_media/l03_diffusion/',
  import.meta.url,
);
const loadJson = <T>(name: string) =>
  (JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: T }).data;
const manifest = JSON.parse(
  readFileSync(new URL('denoisers.tensors.json', dataDir), 'utf8'),
) as TensorManifest;
const file = readFileSync(new URL(manifest.file, dataDir));
const tensors = parseTensors(
  manifest,
  file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer,
);

interface Check {
  sampling_steps: number;
  steps: number[];
  betas: number[];
  x_T: number[][];
  z: number[][][];
  eps_first: number[][];
  x_0: number[][];
}
const check = loadJson<Check>('check.json');
const schedules = loadJson<Schedules>('schedules.json');
const shapes = loadJson<Record<string, number[][]>>('shapes.json');
const letters = denoiserFrom(tensors, 'letters', 'linear');
const alphaBar = schedules.schedules.linear.alpha_bar;

const worst = (a: ArrayLike<number>, b: readonly number[]) =>
  Math.max(...b.map((v, i) => Math.abs(a[i] - v)));

describe('the sampler in the browser', () => {
  it('visits the same steps with the same betas as Python', () => {
    const { steps, betas } = respace(alphaBar, check.sampling_steps);
    expect(steps).toEqual(check.steps);
    expect(worst(betas, check.betas)).toBeLessThan(1e-3);
    // With all T steps, respacing gives back the training betas.
    const full = respace(alphaBar, schedules.T);
    expect(full.steps[0]).toBe(200);
    expect(full.steps[199]).toBe(1);
    expect(full.betas[0]).toBeCloseTo(schedules.schedules.linear.betas[200], 2);
  });

  it('predicts the same noise as PyTorch', () => {
    const eps = predictNoise(letters, check.x_T.flat(), check.x_T.length, 1);
    expect(worst(eps, check.eps_first.flat())).toBeLessThan(1e-4);
  });

  it('ends on the same points as Python when it is given the same random numbers', () => {
    let x: ArrayLike<number> = check.x_T.flat();
    check.steps.forEach((t, i) => {
      const eps = predictNoise(letters, x, check.x_T.length, t / schedules.T);
      x = pSampleStep(x, eps, check.z[i].flat(), check.betas[i], alphaBar[t]);
    });
    expect(worst(x, check.x_0.flat())).toBeLessThan(0.01);
  });

  it('turns noise into the letters', () => {
    const run = new SamplingRun(letters, alphaBar, 50, 300, 7);
    while (!run.done) run.advance();
    expect(run.frames).toHaveLength(51);
    expect(run.level(50)).toBe(0);
    const data = shapes.letters.flat();
    expect(cloudDistance(run.frames[0], data)).toBeGreaterThan(0.2);
    expect(cloudDistance(run.frames[50], data)).toBeLessThan(0.05);
  });
});

describe('the forward process', () => {
  const { worked } = schedules;

  it('reproduces the worked example', () => {
    const x = qSample(worked.x0, worked.eps, alphaBar[worked.t]);
    expect(worst(x, worked.x_t)).toBeLessThan(1e-3);
    const eps = predictNoise(letters, worked.x_t, 1, worked.t / schedules.T);
    expect(worst(eps, worked.eps_pred)).toBeLessThan(1e-3);
    expect(worst(guessClean(x, eps, alphaBar[worked.t]), worked.x0_guess)).toBeLessThan(2e-3);
  });

  it('is undone exactly by the true noise', () => {
    const x0 = [0.3, -0.4];
    const eps = [1.2, 0.1];
    expect(worst(guessClean(qSample(x0, eps, 0.4), eps, 0.4), x0)).toBeLessThan(1e-6);
  });

  it('draws the same noise for the same seed', () => {
    expect(gaussianPoints(3, 5)).toEqual(gaussianPoints(3, 5));
    expect(gaussianPoints(3, 5)).not.toEqual(gaussianPoints(4, 5));
  });
});

describe('cloudDistance', () => {
  it('averages the nearest distances of both directions', () => {
    // From a: 1. From b: 1 and 3, mean 2. Average of the two directions: 1.5.
    expect(cloudDistance([0, 0], [1, 0, 0, 3])).toBeCloseTo(1.5, 9);
  });
});
