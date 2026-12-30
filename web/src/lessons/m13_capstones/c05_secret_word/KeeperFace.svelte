<!-- The face of one keeper as a small drawing, with the same silhouette it has at the fire. -->
<script lang="ts">
  /** Seat order: Pip, Bramble, Sorrel, Tock. `size` in pixels. */
  let { seat, size = 34 }: { seat: number; size?: number } = $props();

  // Written on the shapes: the build put a <style> block of this file in a sheet the page never loads.
  const HOOD =
    'fill: var(--inst-ink-3); stroke: var(--inst-bg); stroke-width: 1.5; stroke-linejoin: round';
  const DARK = 'fill: var(--inst-bg)';
  const EYE = 'fill: var(--inst-ink)';
  const WIRE = 'stroke: var(--inst-bg); stroke-width: 2';
</script>

<svg
  viewBox="0 0 40 40"
  width={size}
  height={size}
  style="display: block; flex: none"
  aria-hidden="true"
>
  {#if seat === 0}
    <path style={HOOD} d="M8 27 Q9 14 24 5 Q30 15 32 27 A12 11 0 0 1 8 27Z" />
    <circle style={DARK} cx="25" cy="5" r="3" />
    <ellipse style={DARK} cx="20" cy="27" rx="8.5" ry="7.5" />
    <circle style={EYE} cx="16.5" cy="26" r="2" /><circle style={EYE} cx="23.5" cy="26" r="2" />
  {:else if seat === 1}
    <path style={DARK} d="M9 17 4 4 17 12Z M31 17 36 4 23 12Z" />
    <path style={HOOD} d="M4 38 Q3 11 20 10 Q37 11 36 38Z" />
    <ellipse style={DARK} cx="20" cy="25" rx="11" ry="9" />
    <circle style={EYE} cx="15.5" cy="24" r="2.2" /><circle style={EYE} cx="24.5" cy="24" r="2.2" />
  {:else if seat === 2}
    <path style={HOOD} d="M20 1 28 12 H12Z" />
    <circle style={HOOD} cx="20" cy="19" r="11" />
    <ellipse style={DARK} cx="20" cy="19.5" rx="7.8" ry="7" />
    <circle style={EYE} cx="16.8" cy="18.5" r="1.9" /><circle
      style={EYE}
      cx="23.2"
      cy="18.5"
      r="1.9"
    />
    <rect style={DARK} x="9" y="29" width="22" height="6" rx="3" />
    <rect style={DARK} x="23" y="32" width="5" height="8" rx="1" />
  {:else}
    <path style={WIRE} d="M27 12 V6" />
    <circle style={DARK} cx="27" cy="4" r="3" />
    <rect style={HOOD} x="4" y="11" width="32" height="26" rx="2" />
    <rect style={DARK} x="8" y="16" width="24" height="15" rx="1" />
    <circle style={EYE} cx="15" cy="23.5" r="2.2" /><circle style={EYE} cx="25" cy="23.5" r="2.2" />
  {/if}
</svg>
