import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, type TensorManifest } from '@core/data';
import {
  decode,
  decodeBatch,
  decoderFrom,
  klPerDim,
  neighbors,
  reconstructionLoss,
  reparameterize,
  spreadOut,
  tourPoint,
  viewDomain,
  type Latents,
} from './vae';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m09_generative_media/l01_autoencoders_vae/',
  import.meta.url,
);
const loadJson = <T>(name: string) =>
  (JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: T }).data;

function loadDecoder(model: 'vae' | 'ae') {
  const manifest = JSON.parse(
    readFileSync(new URL(`decoder_${model}.tensors.json`, dataDir), 'utf8'),
  ) as TensorManifest;
  const file = readFileSync(new URL(manifest.file, dataDir));
  const buffer = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength);
  return decoderFrom(parseTensors(manifest, buffer as ArrayBuffer));
}

interface Check {
  z: number[][];
  vae: number[][];
  ae: number[][];
}
interface Examples {
  digits: {
    label: number;
    pixels: number[];
    ae: { z: number[]; recon: number };
    vae: { mu: number[]; recon: number };
  }[];
  worked: {
    mu: number[];
    sigma: number[];
    eps: number[];
    z: number[];
    kl_per_dim: number[];
    kl: number;
  };
}

describe('the decoder in the browser', () => {
  const check = loadJson<Check>('decoder_check.json');

  it.each(['vae', 'ae'] as const)('matches the Python %s decoder pixel for pixel', (model) => {
    const decoder = loadDecoder(model);
    expect(decoder.map((layer) => [layer.nIn, layer.nOut])).toEqual([
      [2, 128],
      [128, 256],
      [256, 784],
    ]);
    check.z.forEach(([z1, z2], row) => {
      const pixels = decode(decoder, z1, z2);
      expect(pixels).toHaveLength(784);
      let worst = 0;
      for (let i = 0; i < 784; i++)
        worst = Math.max(worst, Math.abs(pixels[i] - check[model][row][i]));
      expect(worst).toBeLessThan(1e-4);
    });
  });

  it('decodes a batch the same way as one code at a time', () => {
    const decoder = loadDecoder('vae');
    const batch = decodeBatch(decoder, new Float32Array(check.z.flat()), check.z.length);
    const single = decode(decoder, check.z[1][0], check.z[1][1]);
    expect(Array.from(batch.subarray(784, 1568))).toEqual(Array.from(single));
  });
});

describe('the latent map', () => {
  const latents = loadJson<Latents>('latents.json');

  it('shows ±3.5 for the VAE and a much larger region for the plain autoencoder', () => {
    expect(viewDomain(latents.vae)).toEqual([-3.5, 3.5, -3.5, 3.5]);
    const [lo, hi] = viewDomain(latents.ae);
    expect(hi).toBeGreaterThan(20);
    expect(lo).toBe(-hi);
    expect(Math.max(...latents.ae.z1.map(Math.abs))).toBeLessThan(hi);
  });

  it('rests on a typical code, then glides to the next one', () => {
    const centers = latents.vae.typical;
    expect(tourPoint(centers, 3, 0)).toEqual([centers[3][0], centers[3][1]]);
    expect(tourPoint(centers, 3, 0.2)).toEqual([centers[3][0], centers[3][1]]);
    const end = tourPoint(centers, 3, 1);
    expect(end[0]).toBeCloseTo(centers[4][0], 9);
    expect(end[1]).toBeCloseTo(centers[4][1], 9);
    const wrap = tourPoint(centers, 9, 1);
    expect(wrap[0]).toBeCloseTo(centers[0][0], 9);
  });

  it.each(['vae', 'ae'] as const)('stops the %s tour where the named digit is at home', (model) => {
    latents[model].typical.forEach(([z1, z2], digit) => {
      expect(neighbors(latents[model], latents.labels, [z1, z2]).label).toBe(digit);
    });
  });

  it('finds mostly the right digit around a class center', () => {
    const at = latents.vae.class_centers[1];
    const found = neighbors(latents.vae, latents.labels, [at[0], at[1]]);
    expect(found.label).toBe(1);
    expect(found.votes).toBeGreaterThan(10);
    expect(found.nearest).toBeLessThan(0.1);
  });
});

describe('labels on the map', () => {
  const { vae } = loadJson<Latents>('latents.json');

  it('keeps codes that are at least the gap apart, and leaves none out that would fit', () => {
    const kept = spreadOut(vae, 0.3);
    const near = (i: number, j: number) =>
      Math.hypot(vae.z1[i] - vae.z1[j], vae.z2[i] - vae.z2[j]) < 0.3;
    expect(kept.some((i) => kept.some((j) => i !== j && near(i, j)))).toBe(false);
    expect(vae.z1.every((_, i) => kept.some((j) => near(i, j)))).toBe(true);
  });
});

describe('the worked example', () => {
  const { worked } = loadJson<Examples>('examples.json');

  it('adds up: z = mu + sigma * eps', () => {
    const z = reparameterize(worked.mu, worked.sigma, worked.eps);
    z.forEach((value, i) => expect(value).toBeCloseTo(worked.z[i], 2));
  });

  it('computes the same KL as Python', () => {
    const kl = klPerDim(worked.mu, worked.sigma);
    kl.forEach((value, i) => expect(value / worked.kl_per_dim[i]).toBeCloseTo(1, 1));
    expect((kl[0] + kl[1]) / worked.kl).toBeCloseTo(1, 1);
  });

  it('measures the same reconstruction loss as Python', () => {
    const { digits } = loadJson<Examples>('examples.json');
    const decoders = { ae: loadDecoder('ae'), vae: loadDecoder('vae') };
    for (const digit of digits) {
      const input = digit.pixels.map((v) => v / 255);
      const ae = decode(decoders.ae, digit.ae.z[0], digit.ae.z[1]);
      const vae = decode(decoders.vae, digit.vae.mu[0], digit.vae.mu[1]);
      expect(reconstructionLoss(ae, input) / digit.ae.recon).toBeCloseTo(1, 2);
      expect(reconstructionLoss(vae, input) / digit.vae.recon).toBeCloseTo(1, 2);
    }
  });
});
