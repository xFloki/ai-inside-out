/** A repeatable number in [0, 1) for decoration, so a world looks the same on every visit. */
export function hash(n: number): number {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}
