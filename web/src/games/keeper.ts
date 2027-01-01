/**
 * A keeper: one of the four who sit around the fire in Unlit. A cloak, a hood with a dark face and
 * two bright eyes. Each kind has its own silhouette, so you can tell them apart without color.
 */
import * as THREE from 'three';
import { shaded } from './scenery';

export type Kind = 0 | 1 | 2 | 3;
export interface KeeperMaterials {
  cloak: THREE.Material;
  trim: THREE.Material;
  face: THREE.Material;
  eye: THREE.Material;
}

/** How tall each kind stands, with its horns or its antenna. */
export const KEEPER_HEIGHTS = [1.95, 1.75, 2.45, 1.95];

export class Keeper {
  /** Place and turn this one: 0 looks at the viewer. */
  readonly group = new THREE.Group();
  /** The body, which jumps and breathes. What a keeper holds goes in here. */
  readonly figure = new THREE.Group();
  private eyes: THREE.Mesh[];

  constructor(
    readonly kind: Kind,
    { cloak, trim, face, eye }: KeeperMaterials,
  ) {
    this.group.add(this.figure);
    const add = (
      geometry: THREE.BufferGeometry,
      x: number,
      y: number,
      z: number,
      material: THREE.Material = cloak,
    ) => {
      const mesh = shaded(geometry, material);
      mesh.position.set(x, y, z);
      this.figure.add(mesh);
      return mesh;
    };
    // Where the face sits: height, how far forward, radius, and the gap between the eyes.
    let [headY, headZ, faceR, gap] = [1.1, 0.13, 0.24, 0.1];
    if (kind === 0) {
      // Pip: small, with a tall pointed hood that flops to one side.
      add(new THREE.ConeGeometry(0.58, 1.25, 9), 0, 0.62, 0);
      add(new THREE.SphereGeometry(0.36, 10, 8), 0, 1.1, 0);
      add(new THREE.ConeGeometry(0.33, 0.62, 9), 0.05, 1.52, -0.04).rotation.z = -0.22;
      add(new THREE.SphereGeometry(0.07, 7, 5), 0.13, 1.84, -0.04, trim);
    } else if (kind === 1) {
      // Bramble: wide and low, with two horns.
      add(new THREE.CylinderGeometry(0.5, 0.74, 0.95, 10), 0, 0.48, 0);
      add(new THREE.SphereGeometry(0.53, 11, 8), 0, 0.98, 0).scale.set(1, 0.88, 0.95);
      add(new THREE.ConeGeometry(0.11, 0.42, 6), -0.34, 1.5, 0, trim).rotation.z = 0.45;
      add(new THREE.ConeGeometry(0.11, 0.42, 6), 0.34, 1.5, 0, trim).rotation.z = -0.45;
      [headY, headZ, faceR, gap] = [1.0, 0.25, 0.33, 0.14];
    } else if (kind === 2) {
      // Sorrel: tall and thin, with a scarf and a pointed crown.
      add(new THREE.CylinderGeometry(0.24, 0.5, 1.6, 9), 0, 0.8, 0);
      add(new THREE.SphereGeometry(0.33, 10, 8), 0, 1.8, 0);
      add(new THREE.TorusGeometry(0.27, 0.1, 6, 11), 0, 1.47, 0, trim).rotation.x = Math.PI / 2;
      add(new THREE.BoxGeometry(0.14, 0.52, 0.07), 0.2, 1.2, 0.27, trim).rotation.z = 0.12;
      add(new THREE.ConeGeometry(0.2, 0.3, 6), 0, 2.18, -0.02);
      [headY, headZ, faceR, gap] = [1.8, 0.12, 0.23, 0.09];
    } else {
      // Tock: boxy, with an antenna.
      add(new THREE.CylinderGeometry(0.42, 0.62, 0.85, 4, 1, false, Math.PI / 4), 0, 0.43, 0);
      add(new THREE.BoxGeometry(0.74, 0.58, 0.62), 0, 1.14, 0);
      add(new THREE.CylinderGeometry(0.022, 0.022, 0.34, 5), 0.18, 1.58, 0, trim);
      add(new THREE.SphereGeometry(0.075, 7, 6), 0.18, 1.77, 0, trim);
      [headY, gap] = [1.14, 0.13];
    }
    if (kind === 3) add(new THREE.BoxGeometry(0.58, 0.36, 0.05), 0, headY, 0.31, face);
    else {
      const disc = add(new THREE.SphereGeometry(faceR, 11, 8), 0, headY - 0.01, headZ, face);
      disc.scale.set(1.05, 0.9, 1);
    }
    const eyeZ = kind === 3 ? 0.35 : headZ + faceR * 0.93;
    this.eyes = [-1, 1].map((side) => {
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 6), eye);
      mesh.position.set(side * gap, headY + 0.02, eyeZ);
      this.figure.add(mesh);
      return mesh;
    });
  }

  /**
   * Breathes, blinks every few seconds and, for a `hop` between 0 and 1, jumps. `seed` keeps
   * several keepers from doing it together. Depends on nothing but its arguments.
   */
  pose(t: number, hop: number, seed: number) {
    const up = Math.sin(Math.PI * Math.min(1, Math.max(0, hop)));
    this.figure.position.y = up * 0.42;
    this.figure.rotation.x = 0.03 * Math.sin(t * 1.3 + seed * 1.9);
    this.figure.scale.set(1 - up * 0.06, 1 + up * 0.09, 1 - up * 0.06);
    const blink = (t * 0.31 + seed * 0.27) % 1 > 0.965 ? 0.15 : 1;
    for (const eye of this.eyes) eye.scale.set(1, blink * 1.25, 0.6);
  }
}
