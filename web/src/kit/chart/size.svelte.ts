/**
 * Tracks an element's content box so SVG and canvas views can lay out in
 * real pixels and stay readable from 360px phones to the 1100px breakout.
 *
 *   const box = new ElementSize();
 *   <div use:box.observe> <svg width={box.width} height={box.height}>…</svg> </div>
 *
 * Before the first measurement (and during server rendering) the size is the
 * fallback passed to the constructor.
 */
export class ElementSize {
  width = $state(0);
  height = $state(0);

  constructor(fallbackWidth = 640, fallbackHeight = 360) {
    this.width = fallbackWidth;
    this.height = fallbackHeight;
  }

  observe = (node: HTMLElement) => {
    const apply = (w: number, h: number) => {
      if (w > 0) this.width = w;
      if (h > 0) this.height = h;
    };
    const rect = node.getBoundingClientRect();
    apply(rect.width, rect.height);
    const observer = new ResizeObserver((entries) => {
      const box = entries[0].contentRect;
      apply(box.width, box.height);
    });
    observer.observe(node);
    return { destroy: () => observer.disconnect() };
  };
}

/** Nice round tick values covering [lo, hi], about `count` of them. */
export function niceTicks(lo: number, hi: number, count = 5): number[] {
  if (!Number.isFinite(lo) || !Number.isFinite(hi) || lo === hi) return [lo];
  const span = hi - lo;
  const raw = span / Math.max(1, count);
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const step = (norm >= 5 ? 10 : norm >= 2 ? 5 : norm >= 1 ? 2 : 1) * mag;
  const start = Math.ceil(lo / step - 1e-9) * step;
  const out: number[] = [];
  for (let v = start; v <= hi + step * 1e-9; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}
