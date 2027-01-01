# The base of the 3D games

What every 3D game needs and no game should write again. "Unlit"
(`src/lessons/m13_capstones/c05_secret_word/`) and the ghost car (`src/build/ghost/`) are built on it.
Unlit is the reference for how a game looks: flat faces, instrument grays, one warm light.

| File               | What it does                                                                                 |
| ------------------ | -------------------------------------------------------------------------------------------- |
| `GameStage.svelte` | The canvas: loads the world, size, theme, loop, what to do without WebGL, cleaning up        |
| `world.ts`         | `World`, the base class of a 3D world: renderer, camera, materials by name, points on screen |
| `scenery.ts`       | Things that stand in more than one game: pines, the camp fire, dots for stars and fireflies  |
| `keeper.ts`        | The four keepers of Unlit, with their breathing, blinking and jumping                        |
| `palette.ts`       | The colors of the site, read from the page                                                   |
| `stage.ts`         | The parts of the stage without Svelte: the WebGL check, the height, the loop                 |
| `hash.ts`          | A repeatable random number for decoration                                                    |

`World` is a template method, as in Java: an abstract class runs the steps, and the game fills in two
of them. `build()` puts things in the scene, once. `paint(palette)` gives them their colors, again for
each theme. They do not run in the constructor, because the fields of the game's own class do not exist
there yet.

## Start a new game

1. **The rules**, in a `.ts` file with no clock, no drawing and no three, so that a test can play it.
2. **The world**, in `world.ts`:

   ```ts
   import * as THREE from 'three';
   import type { Palette } from '@/games/palette';
   import { World, mix } from '@/games/world';

   export class Pond extends World {
     private frog!: THREE.Mesh;

     constructor(canvas: HTMLCanvasElement) {
       super(canvas, { fov: (aspect) => (aspect < 1.25 ? 41 : 31), far: 100, exposure: 1.1 });
     }
     protected build() {
       this.frog = new THREE.Mesh(new THREE.SphereGeometry(0.5, 8, 6), this.solid('frog'));
       this.scene.add(this.frog, new THREE.HemisphereLight());
       this.camera.position.set(0, 2, 8);
     }
     protected paint(p: Palette) {
       this.solid('frog').color.copy(mix(p.dim, p.light, 0.5));
     }
     draw(state: { hop: number }) {
       this.frog.position.y = state.hop;
       this.render();
     }
   }
   ```

3. **The stage**, in the game's component. Names, bubbles and buttons are ordinary HTML over the
   canvas, so they stay sharp and a screen reader finds them:

   ```svelte
   <script lang="ts">
     import GameStage from '@/games/GameStage.svelte';
     import type { Pond } from './world';

     let world = $state.raw<Pond | null>(null);
     function frame(dt: number, t: number) {
       // move the game on by dt seconds, then:
       world?.draw({ hop: Math.abs(Math.sin(t * 3)) });
     }
   </script>

   <GameStage
     load={() => import('./world').then((m) => m.Pond)}
     {frame}
     label="A frog by a pond."
     ratio={[0.62, 0.95]}
     limits={[300, 460]}
     bind:world
   />
   ```

Use `frame` for a game that runs by itself. Use `draw` instead for a picture that is a function of its
props, as a scene on a `Timeline` must be to be scrubbed and filmed: no clock, no random numbers, and
nothing kept from one picture to the next. `Island.svelte` of Unlit is the example.

## Rules

- **Only a world imports three.** `world.ts`, `scenery.ts` and `keeper.ts` here, and the game's own
  world. Everything else imports their types at most, and the world comes with a dynamic import. Otherwise
  every page that mentions the game downloads three.
- **The game goes on without WebGL.** `bind:flat` says there is no picture. Show a plan or a map.
- **A part comes in here when a second game needs it as it is.** A game with other trees makes its own.
