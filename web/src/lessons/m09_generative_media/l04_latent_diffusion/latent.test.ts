import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, type TensorManifest } from '@core/data';
import { layersFrom } from '@lessons/m09_generative_media/_shared/mlp';
import {
  NO_LABEL,
  alphaBars,
  decodeAll,
  gaussianPoints,
  guided,
  nearestLabels,
  neighborhood,
  netFrom,
  predict,
  samplePath,
  spread,
  type Guidance,
  type Latents,
} from './latent';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m09_generative_media/l04_latent_diffusion/',
  import.meta.url,
);
const loadJson = <T>(name: string) =>
  (JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: T }).data;
function loadBin(name: string) {
  const manifest = JSON.parse(
    readFileSync(new URL(`${name}.tensors.json`, dataDir), 'utf8'),
  ) as TensorManifest;
  const file = readFileSync(new URL(manifest.file, dataDir));
  return parseTensors(
    manifest,
    file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer,
  );
}

interface Run {
  conditional: number[][];
  unconditional: number[][];
  end: number[][];
}
interface Check {
  label: number;
  scale: number;
  n_steps: number;
  start: number[][];
  diffusion: Run;
  flow: Run;
  decoder: { z: number[][]; pixels: number[][] };
}

const check = loadJson<Check>('check.json');
const guidance = loadJson<Guidance>('guidance.json');
const latents = loadJson<Latents>('latents.json');
const nets = loadBin('nets');
const n = check.start.length;
const start = new Float32Array(check.start.flat());
const worst = (a: ArrayLike<number>, b: readonly number[]) =>
  Math.max(...b.map((v, i) => Math.abs(a[i] - v)));

describe.each(['diffusion', 'flow'] as const)('the %s model in the browser', (kind) => {
  const net = netFrom(nets, kind);

  it('predicts what PyTorch predicts, with and without the label', () => {
    expect(
      worst(predict(net, start, n, 0.5, check.label), check[kind].conditional.flat()),
    ).toBeLessThan(1e-4);
    expect(
      worst(predict(net, start, n, 0.5, NO_LABEL), check[kind].unconditional.flat()),
    ).toBeLessThan(1e-4);
  });

  it('ends where the Python sampler ends', () => {
    const path = samplePath(kind, net, start, check.label, check.scale, check.n_steps);
    expect(path).toHaveLength(check.n_steps + 1);
    expect(worst(path[check.n_steps], check[kind].end.flat())).toBeLessThan(2e-3);
  });

  it('listens to the label more as the scale grows', () => {
    const noise = gaussianPoints(5, 80);
    const hits = (scale: number) =>
      nearestLabels(samplePath(kind, net, noise, 3, scale, 20)[20], latents).filter((l) => l === 3)
        .length / 80;
    expect(hits(0)).toBeLessThan(0.3);
    expect(hits(3)).toBeGreaterThan(0.8);
  });
});

describe('guidance', () => {
  it('reproduces the worked example', () => {
    const { x, t01, label, scale, guided: expected } = guidance.worked;
    expect(
      worst(guided(netFrom(nets, 'diffusion'), x, 1, t01, label, scale), expected),
    ).toBeLessThan(1e-3);
  });

  it('is the plain conditional prediction at scale 1', () => {
    const net = netFrom(nets, 'flow');
    const plain = predict(net, start, n, 0.3, 7);
    expect(worst(guided(net, start, n, 0.3, 7, 1), Array.from(plain))).toBeLessThan(1e-5);
  });
});

describe('helpers', () => {
  it('builds the schedule of the diffusion lesson', () => {
    expect(Math.sqrt(alphaBars()[50])).toBeCloseTo(0.725, 3);
    expect(Math.sqrt(alphaBars()[200])).toBeCloseTo(0.006, 3);
  });

  it('tells codes past the region from codes in a shared part of it', () => {
    const net = netFrom(nets, 'diffusion');
    const noise = gaussianPoints(1, 60);
    const at = (digit: number, steps: number) =>
      neighborhood(samplePath('diffusion', net, noise, digit, 8, steps)[steps], latents, digit);
    expect(at(2, 20).missDistance).toBeGreaterThan(0.3); // the 2s overshoot
    expect(at(2, 50).hits).toBeGreaterThan(54); // smaller steps repair that
    const nines = at(9, 20);
    expect(nines.hits).toBeLessThan(30);
    expect(nines.missDistance).toBeLessThan(0.15); // the 9s sit among real 9s, and more 4s
    expect(nines.rival).toBe(4);
  });

  it('measures the spread along both axes', () => {
    expect(spread([0, 0, 2, 4])).toBeCloseTo((1 + 2) / 2, 9);
  });

  it('decodes codes to the same pixels as Python', () => {
    const pixels = decodeAll(
      layersFrom(loadBin('decoder')),
      new Float32Array(check.decoder.z.flat()),
    );
    expect(worst(pixels, check.decoder.pixels.flat())).toBeLessThan(1e-4);
  });
});
