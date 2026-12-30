<!-- A map seen from above: floor, doors, and what is in it. -->
<script lang="ts">
  import { COLS, ROWS, doors, type Floor } from './map';
  import { spot, type Dungeon, type Monster } from './game';

  interface Props {
    floor: Floor;
    dungeon?: Dungeon | null;
    /** Where you are, and which monsters are left, while a game is on. */
    you?: number | null;
    monsters?: readonly Monster[] | null;
    label: string;
  }
  let { floor, dungeon = null, you = null, monsters = null, label }: Props = $props();

  const ends = $derived(doors(floor));
  const path = $derived(
    floor.map((open, i) => (open ? `M${i % COLS} ${Math.floor(i / COLS)}h1v1h-1z` : '')).join(''),
  );
</script>

<svg viewBox="0 0 {COLS} {ROWS}" role="img" aria-label={label}>
  <path class="floor" d={path} />
  {#if dungeon}
    {#each [...dungeon.things] as [cell, thing] (cell)}
      {@const [x, y] = spot(cell)}
      <circle class={thing} cx={x + 0.5} cy={y + 0.5} r="0.3" />
    {/each}
    {#each monsters ?? dungeon.monsters as m (m.id)}
      {@const [x, y] = spot(m.cell)}
      <circle class="monster" cx={x + 0.5} cy={y + 0.5} r={m.kind === 'ogre' ? 0.55 : 0.36} />
    {/each}
  {/if}
  {#if ends}
    {@const [sx, sy] = spot(you ?? ends.start)}
    {@const [ex, ey] = spot(ends.exit)}
    <rect class="exit" x={ex} y={ey} width="1" height="1" />
    <circle class="you" cx={sx + 0.5} cy={sy + 0.5} r="0.5" />
  {/if}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    background: var(--surface-sunk);
  }
  .floor {
    fill: color-mix(in srgb, var(--text) 26%, var(--surface));
  }
  .monster {
    fill: var(--c-grad);
  }
  .gem {
    fill: var(--c-vector);
  }
  .potion {
    fill: var(--c-attention);
  }
  .exit {
    fill: var(--c-prob);
  }
  .you {
    fill: var(--c-token);
  }
</style>
