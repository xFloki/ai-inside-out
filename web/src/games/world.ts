/**
 * World: the base class of a game's 3D world. It owns what is the same in all of them: renderer,
 * scene, camera, size, materials by name, colors and cleaning up.
 *
 * A template method, as in Java: `open` runs the steps in order, and a game fills in two of them.
 *
 *   export class Meadow extends World {
 *     constructor(canvas: HTMLCanvasElement) { super(canvas, { fov: () => 40, exposure: 1.1 }); }
 *     protected build() { ... }          // put things in `this.scene`, once
 *     protected paint(p: Palette) { ... } // give the materials their colors, again for each theme
 *     draw(state: MeadowState) { ...; this.render(); }
 *   }
 *
 * This file, `scenery.ts`, `keeper.ts` and each game's own world are the only ones that import
 * three. GameStage.svelte loads them with a dynamic import, so no other page pays for it.
 */
import * as THREE from 'three';
import type { Palette } from './palette';

export interface WorldOptions {
  /** The vertical angle of the camera in degrees, for a width divided by a height. */
  fov: (aspect: number) => number;
  /** The farthest thing the camera sees. */
  far: number;
  /** How bright the picture is. */
  exposure: number;
  /** Lights that ask for it cast shadows. */
  shadows?: boolean;
  /** Let the page show through where nothing is drawn. */
  clear?: boolean;
}

/** A point of the canvas, in CSS pixels. */
export interface Spot {
  x: number;
  y: number;
}

/** A color on the way from one to another. */
export const mix = (from: string, to: string, amount: number): THREE.Color =>
  new THREE.Color().setStyle(from).lerp(new THREE.Color().setStyle(to), amount);

export abstract class World {
  protected readonly scene = new THREE.Scene();
  protected readonly camera: THREE.PerspectiveCamera;
  protected readonly renderer: THREE.WebGLRenderer;
  protected palette!: Palette;
  private readonly fov: WorldOptions['fov'];
  private readonly solids = new Map<string, THREE.MeshStandardMaterial>();
  private readonly flats = new Map<string, THREE.MeshBasicMaterial>();
  private width = 1;
  private height = 1;

  constructor(canvas: HTMLCanvasElement, options: WorldOptions) {
    const { fov, far, exposure, shadows = false, clear = false } = options;
    this.fov = fov;
    this.camera = new THREE.PerspectiveCamera(fov(1), 1, 0.1, far);
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: clear });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = exposure;
    this.renderer.shadowMap.enabled = shadows;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
  }

  /** Everything a world needs before its first picture. Not in the constructor, because there the
   * fields of the game's own class do not exist yet. */
  open(palette: Palette) {
    this.palette = palette;
    this.build();
    this.paint(palette);
  }
  /** Put the things of this world in `scene`. Runs once. */
  protected abstract build(): void;
  /** Give everything its color. Runs after `build`, and again when the theme changes. */
  protected abstract paint(palette: Palette): void;

  setPalette(palette: Palette) {
    this.palette = palette;
    this.paint(palette);
  }

  /** The material with this name, lit and flat-shaded. The first call makes it. */
  protected solid(name: string, options: THREE.MeshStandardMaterialParameters = {}) {
    let material = this.solids.get(name);
    if (!material) {
      material = new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true, ...options });
      this.solids.set(name, material);
    }
    return material;
  }
  /** The same for a material that no light changes: eyes, lamps, marks on the ground. */
  protected flat(name: string) {
    let material = this.flats.get(name);
    if (!material) this.flats.set(name, (material = new THREE.MeshBasicMaterial()));
    return material;
  }

  resize(width: number, height: number, ratio: number) {
    this.width = Math.max(1, width);
    this.height = Math.max(1, height);
    this.renderer.setPixelRatio(Math.min(2, ratio));
    this.renderer.setSize(this.width, this.height, false);
    this.camera.aspect = this.width / this.height;
    this.camera.fov = this.fov(this.camera.aspect);
    this.camera.updateProjectionMatrix();
  }

  protected render() {
    this.renderer.render(this.scene, this.camera);
  }

  /** Where a point of the world lands on the canvas, for a name or a bubble placed over it. */
  protected spot(x: number, y: number, z: number): Spot {
    const v = new THREE.Vector3(x, y, z).project(this.camera);
    return { x: ((v.x + 1) / 2) * this.width, y: ((1 - v.y) / 2) * this.height };
  }

  /** Empty a group whose things are made again later, such as a flock. */
  protected empty(group: THREE.Object3D) {
    freeGeometry(group);
    group.clear();
  }

  dispose() {
    freeGeometry(this.scene);
    this.scene.traverse((object) => {
      if (object instanceof THREE.Mesh || object instanceof THREE.Points)
        for (const material of [object.material].flat() as THREE.Material[]) material.dispose();
    });
    for (const material of [...this.solids.values(), ...this.flats.values()]) material.dispose();
    this.renderer.dispose();
  }
}

function freeGeometry(root: THREE.Object3D) {
  root.traverse((object) => {
    if (object instanceof THREE.Mesh || object instanceof THREE.Points) object.geometry.dispose();
  });
}
