/** Scenery that more than one game uses. A game with other trees or another sky makes its own. */
import * as THREE from 'three';
import { hash } from './hash';
import type { Palette } from './palette';
import { mix } from './world';

/** A mesh that catches shadows and, unless told otherwise, casts one. */
export function shaded(geometry: THREE.BufferGeometry, material: THREE.Material, casts = true) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.castShadow = casts;
  mesh.receiveShadow = true;
  return mesh;
}

/** Stars, fireflies, dust: one dot at each [x, y, z] of a flat list. */
export function dots(at: number[], look: THREE.PointsMaterialParameters) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  return new THREE.Points(geometry, new THREE.PointsMaterial(look));
}

/** A pine with three tiers, about 2.2 tall at scale 1. */
export function pine(trunk: THREE.Material, leaves: THREE.Material): THREE.Group {
  const group = new THREE.Group();
  const stem = shaded(new THREE.CylinderGeometry(0.07, 0.1, 0.5, 5), trunk);
  stem.position.y = 0.25;
  group.add(stem);
  for (let i = 0; i < 3; i++) {
    const tier = shaded(new THREE.ConeGeometry(0.62 - i * 0.16, 0.85, 6), leaves);
    tier.position.y = 0.8 + i * 0.5;
    group.add(tier);
  }
  return group;
}

/** A ring of stones, crossed logs, a flame of three cones, embers, and the light they give. */
export class CampFire {
  readonly group = new THREE.Group();
  private flame = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.95 });
  private core = new THREE.MeshBasicMaterial();
  private light = new THREE.PointLight(undefined, 0, 16, 1.6);
  private cones: THREE.Mesh[] = [];
  private embers: THREE.Mesh[] = [];

  constructor(stone: THREE.Material, wood: THREE.Material) {
    const { group, flame, core, light } = this;
    for (let i = 0; i < 8; i++) {
      const angle = (i / 8) * Math.PI * 2;
      const rock = shaded(new THREE.DodecahedronGeometry(0.17 + hash(i + 90) * 0.06, 0), stone);
      rock.position.set(Math.cos(angle) * 0.72, 0.08, Math.sin(angle) * 0.72);
      rock.rotation.y = hash(i + 100) * 3;
      group.add(rock);
    }
    for (let i = 0; i < 3; i++) {
      const log = shaded(new THREE.CylinderGeometry(0.07, 0.08, 0.95, 6), wood);
      log.rotation.set(Math.PI / 2.35, (i / 3) * Math.PI * 2, 0, 'YXZ');
      log.position.y = 0.2;
      group.add(log);
    }
    const sizes: [radius: number, height: number, material: THREE.Material][] = [
      [0.34, 1.05, flame],
      [0.24, 0.8, flame],
      [0.15, 0.6, core],
    ];
    for (const [radius, height, material] of sizes) {
      const cone = new THREE.Mesh(new THREE.ConeGeometry(radius, height, 6), material);
      cone.position.y = 0.25 + height / 2;
      this.cones.push(cone);
    }
    for (let i = 0; i < 14; i++)
      this.embers.push(new THREE.Mesh(new THREE.OctahedronGeometry(0.03, 0), core));
    light.position.set(0, 1.1, 0);
    light.castShadow = true;
    light.shadow.mapSize.set(1024, 1024);
    light.shadow.bias = -0.004;
    light.shadow.radius = 4;
    group.add(...this.cones, ...this.embers, light);
  }

  paint(p: Palette) {
    this.flame.color.setStyle(p.token);
    this.core.color.copy(mix(p.token, p.light, 0.65));
    this.light.color.setStyle(p.token);
  }

  /** The flame breathes with a few sines of the time, so the same `t` gives the same fire. */
  burn(t: number) {
    const flicker =
      0.5 + 0.2 * Math.sin(t * 7.3) + 0.15 * Math.sin(t * 12.1 + 1) + 0.15 * Math.sin(t * 3.7 + 2);
    this.cones.forEach((cone, i) => {
      const wobble = Math.sin(t * (5 + i * 1.7) + i * 2);
      cone.scale.set(1 + 0.08 * wobble, 0.9 + 0.22 * flicker + 0.06 * wobble, 1 - 0.08 * wobble);
      cone.rotation.y = t * (0.6 + i * 0.3);
      cone.position.x = 0.03 * wobble;
    });
    this.embers.forEach((ember, i) => {
      const life = (t * (0.22 + hash(i) * 0.2) + hash(i + 7)) % 1;
      const angle = hash(i + 14) * Math.PI * 2 + t * 0.4;
      const radius = 0.1 + life * (0.3 + hash(i + 21) * 0.5);
      ember.position.set(Math.cos(angle) * radius, 0.7 + life * 2.6, Math.sin(angle) * radius);
      ember.scale.setScalar(1 - life * 0.9);
    });
    this.light.intensity = 30 + 11 * flicker;
  }
}
