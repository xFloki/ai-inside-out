/** The arithmetic of `compress.py` for a single number, so the page can run it live. */

/** Map a value in [low, high] onto the 256 integers from -128 to 127. */
export function toInt8(value: number, low: number, high: number): number {
  const step = Math.round(((value - low) / (high - low)) * 255);
  return Math.min(255, Math.max(0, step)) - 128;
}

/** The value an int8 code stands for. */
export function fromInt8(code: number, low: number, high: number): number {
  return low + ((code + 128) / 255) * (high - low);
}

/** The single bit that binary quantization keeps: 1 if the number is positive. */
export function toBit(value: number): 0 | 1 {
  return value > 0 ? 1 : 0;
}

/** Bytes in decimal units: 153600000000 -> "154 GB". */
export function fmtBytes(bytes: number): string {
  const units = ['bytes', 'kB', 'MB', 'GB', 'TB', 'PB'];
  let value = bytes;
  let unit = 0;
  while (value >= 999.5 && unit < units.length - 1) {
    value /= 1000;
    unit += 1;
  }
  const digits = unit === 0 || value >= 99.95 || Number.isInteger(value) ? 0 : 1;
  return `${value.toFixed(digits)} ${units[unit]}`;
}
