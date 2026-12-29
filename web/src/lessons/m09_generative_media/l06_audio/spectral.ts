/**
 * The spectrogram of the lesson's Python (`stft` in spectrogram.py), for the browser: the same
 * Hann fade, the same reflected edges, checked against NumPy in spectral.test.ts.
 */

/** In-place radix-2 Fourier transform. The length must be a power of two. */
export function fft(re: Float64Array, im: Float64Array): void {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j]!, re[i]!];
      [im[i], im[j]] = [im[j]!, im[i]!];
    }
  }
  for (let size = 2; size <= n; size *= 2) {
    const half = size / 2;
    for (let k = 0; k < half; k++) {
      const angle = (-2 * Math.PI * k) / size;
      const c = Math.cos(angle);
      const s = Math.sin(angle);
      for (let a = k; a < n; a += size) {
        const b = a + half;
        const x = re[b]! * c - im[b]! * s;
        const y = re[b]! * s + im[b]! * c;
        re[b] = re[a]! - x;
        im[b] = im[a]! - y;
        re[a]! += x;
        im[a]! += y;
      }
    }
  }
}

export interface Spectrogram {
  /** Loudness per slice and frequency, `slices * bins` values, slice after slice. */
  values: Float32Array;
  slices: number;
  bins: number;
}

/** Reads a sample as if the sound were mirrored at both ends. */
function mirrored(samples: Float32Array, i: number): number {
  const last = samples.length - 1;
  if (last <= 0) return samples[0] ?? 0;
  const at = Math.abs(i) % (2 * last);
  return samples[at > last ? 2 * last - at : at]!;
}

/**
 * Loudness of every frequency in every short slice. `size` is the transform length: a window
 * shorter than it is padded with zeros, which draws the same spectrum with more points.
 */
export function spectrogram(
  samples: Float32Array,
  window: number,
  hop: number,
  size = window,
  bins = size / 2 + 1,
): Spectrogram {
  const slices = Math.floor(samples.length / hop) + 1;
  const values = new Float32Array(slices * bins);
  const fade = Float64Array.from(
    { length: window },
    (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / window),
  );
  const re = new Float64Array(size);
  const im = new Float64Array(size);
  for (let s = 0; s < slices; s++) {
    re.fill(0);
    im.fill(0);
    const start = s * hop - window / 2;
    for (let i = 0; i < window; i++) re[i] = mirrored(samples, start + i) * fade[i]!;
    fft(re, im);
    for (let k = 0; k < bins; k++) values[s * bins + k] = Math.hypot(re[k]!, im[k]!);
  }
  return { values, slices, bins };
}

/** Decibels below the loudest spot, mapped to 0..1 over `range` decibels. */
export function toDecibels({ values, slices, bins }: Spectrogram, range = 65): Spectrogram {
  let top = 1e-4;
  for (const v of values) if (v > top) top = v;
  const out = values.map((v) =>
    Math.max(0, 1 + (20 * Math.log10(Math.max(v, 1e-9) / top)) / range),
  );
  return { values: out, slices, bins };
}

/** How strongly `frequency` is present, and the shift at which a probe wave lines up best. */
export function match(samples: ArrayLike<number>, frequency: number, rate: number) {
  let c = 0;
  let s = 0;
  for (let i = 0; i < samples.length; i++) {
    const angle = (2 * Math.PI * frequency * i) / rate;
    c += samples[i]! * Math.cos(angle);
    s += samples[i]! * Math.sin(angle);
  }
  return { strength: (2 * Math.hypot(c, s)) / samples.length, shift: Math.atan2(s, c) };
}

/** Test sounds made on the spot. */
export function whistle(length: number, rate: number): Float32Array {
  let angle = 0;
  return Float32Array.from({ length }, (_, i) => {
    const f = 1700 - 1300 * Math.cos((2 * Math.PI * i) / length);
    angle += (2 * Math.PI * f) / rate;
    return 0.4 * Math.sin(angle);
  });
}

export function notesAndClicks(length: number, rate: number): Float32Array {
  const out = Float32Array.from({ length }, (_, i) => {
    const t = (2 * Math.PI * i) / rate;
    // Fade in and out over 0.1 s: a hard edge is a click of its own.
    const fade = Math.min(1, i / (0.1 * rate), (length - 1 - i) / (0.1 * rate));
    return 0.12 * fade * (Math.sin(1000 * t) + Math.sin(1040 * t));
  });
  for (const at of [0.5, 0.5 + (0.045 * rate) / length]) {
    const start = Math.round(at * length);
    for (let i = 0; i < 12; i++) out[start + i]! += i % 2 ? -0.8 : 0.8;
  }
  return out;
}

/** Averages neighbors down to a lower sample rate. */
export function resample(samples: Float32Array, from: number, to: number): Float32Array {
  const step = from / to;
  return Float32Array.from({ length: Math.floor(samples.length / step) }, (_, i) => {
    const a = Math.floor(i * step);
    const b = Math.max(a + 1, Math.floor((i + 1) * step));
    let sum = 0;
    for (let k = a; k < b; k++) sum += samples[k]!;
    return sum / (b - a);
  });
}
