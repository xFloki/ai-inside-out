/**
 * The island: a small Three.js world with a fire and four lantern keepers.
 *
 * `World.draw(state)` renders one frame and returns where things landed on screen,
 * so the component can place name tags, speech bubbles and vote arrows as ordinary
 * DOM on top of the canvas. The picture depends only on `state`: no clock, no
 * random numbers. That is what lets the scene be scrubbed and captured.
 *
 * This file is the only place that imports three, and the component loads it with a
 * dynamic import, so no other page of the site pays for it.
 */
import * as THREE from 'three';

export type Lantern = 'shut' | 'lit' | 'dark';

export interface KeeperState {
  /** 0 to 1: how far through its little jump the keeper is. */
  hop: number;
  lantern: Lantern;
  /** A ring on the ground under the keeper the inspector is showing. */
  selected: boolean;
  /** 0 to 1: leaning in toward the fire while it talks. */
  lean: number;
}

export interface WorldState {
  /** Scene time in seconds. Drives the flame, the embers and a slow camera sway. */
  t: number;
  keepers: KeeperState[];
  /** Extra camera angle in radians, from dragging. */
  azimuth: number;
}

export interface Palette {
  ground: string;
  rock: string;
  body: string;
  dark: string;
  light: string;
  dim: string;
  /** The color of words: the fire (what was said out loud) and a lit lantern (the secret). */
  token: string;
}

export interface ScreenPoint {
  x: number;
  y: number;
}

export interface Projection {
  heads: ScreenPoint[];
  feet: ScreenPoint[];
  lanterns: ScreenPoint[];
  fire: ScreenPoint;
}

/** Where the four keepers stand, in seat order. The open side of the arc faces the viewer. */
export const SEATS: readonly [number, number][] = [
  [-2.55, 1.35],
  [-1.5, -2.0],
  [1.5, -2.0],
  [2.55, 1.35],
];

const HEAD_HEIGHTS = [1.75, 1.45, 2.05, 1.6];

/** A repeatable number in [0, 1) for decoration, so the island looks the same on every visit. */
function hash(n: number): number {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

interface Keeper {
  group: THREE.Group;
  figure: THREE.Group;
  core: THREE.MeshStandardMaterial;
  shutter: THREE.Mesh;
  glow: THREE.PointLight;
  ring: THREE.Mesh;
  lanternAnchor: THREE.Object3D;
  headTop: number;
}

export class World {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  private keepers: Keeper[] = [];
  private flames: THREE.Mesh[] = [];
  private embers: THREE.Mesh[] = [];
  private fireLight = new THREE.PointLight();
  private moon = new THREE.DirectionalLight();
  private hemi = new THREE.HemisphereLight();
  private materials: Record<string, THREE.MeshStandardMaterial> = {};
  private width = 1;
  private height = 1;
  private palette: Palette;

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.palette = palette;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.build();
    this.setPalette(palette);
  }

  private material(name: string, options: THREE.MeshStandardMaterialParameters = {}) {
    this.materials[name] ??= new THREE.MeshStandardMaterial({
      roughness: 0.95,
      metalness: 0,
      flatShading: true,
      ...options,
    });
    return this.materials[name];
  }

  private mesh(geometry: THREE.BufferGeometry, material: THREE.Material, shadow = true) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = shadow;
    mesh.receiveShadow = true;
    return mesh;
  }

  private build() {
    const ground = this.material('ground');
    const rock = this.material('rock');
    const body = this.material('body');
    const dark = this.material('dark');

    // The island: a flat top, a rim, and a rough underside so it reads as floating.
    const top = this.mesh(new THREE.CylinderGeometry(5.3, 4.9, 0.5, 11), ground, false);
    top.position.y = -0.25;
    const under = this.mesh(new THREE.ConeGeometry(4.9, 3.6, 11), rock, false);
    under.rotation.x = Math.PI;
    under.position.y = -2.3;
    this.scene.add(top, under);
    for (let i = 0; i < 5; i++) {
      const chunk = this.mesh(new THREE.DodecahedronGeometry(0.35 + hash(i) * 0.5, 0), rock, false);
      const angle = hash(i + 10) * Math.PI * 2;
      chunk.position.set(Math.cos(angle) * 6.6, -1.4 - hash(i + 20) * 1.6, Math.sin(angle) * 5.2);
      chunk.rotation.set(hash(i + 30) * 3, hash(i + 40) * 3, 0);
      this.scene.add(chunk);
    }

    // Stones, pines and stumps around the rim.
    for (let i = 0; i < 9; i++) {
      const angle = (i / 9) * Math.PI * 2 + 0.3;
      const radius = 4.1 + hash(i + 50) * 0.6;
      if (Math.sin(angle) > 0.55) continue; // keep the side that faces the viewer open
      if (i % 3 === 0) {
        this.scene.add(this.pine(Math.cos(angle) * radius, Math.sin(angle) * radius, 0.8 + hash(i) * 0.5));
      } else {
        const stone = this.mesh(new THREE.DodecahedronGeometry(0.22 + hash(i + 60) * 0.3, 0), rock);
        stone.position.set(Math.cos(angle) * radius, 0.12, Math.sin(angle) * radius);
        stone.rotation.set(hash(i + 70) * 3, hash(i + 80) * 3, 0);
        this.scene.add(stone);
      }
    }

    // The fire: a ring of stones, crossed logs, a flame made of three cones, and embers.
    for (let i = 0; i < 8; i++) {
      const angle = (i / 8) * Math.PI * 2;
      const stone = this.mesh(new THREE.DodecahedronGeometry(0.17 + hash(i + 90) * 0.06, 0), rock);
      stone.position.set(Math.cos(angle) * 0.72, 0.08, Math.sin(angle) * 0.72);
      stone.rotation.y = hash(i + 100) * 3;
      this.scene.add(stone);
    }
    for (let i = 0; i < 3; i++) {
      const log = this.mesh(new THREE.CylinderGeometry(0.07, 0.08, 0.95, 6), dark);
      log.rotation.set(Math.PI / 2.35, (i / 3) * Math.PI * 2, 0, 'YXZ');
      log.position.y = 0.2;
      this.scene.add(log);
    }
    const flame = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.95 });
    const flameCore = new THREE.MeshBasicMaterial();
    this.materials.flame = flame as unknown as THREE.MeshStandardMaterial;
    this.materials.flameCore = flameCore as unknown as THREE.MeshStandardMaterial;
    const sizes: [number, number, THREE.Material][] = [
      [0.34, 1.05, flame],
      [0.24, 0.8, flame],
      [0.15, 0.6, flameCore],
    ];
    sizes.forEach(([radius, height, material]) => {
      const cone = new THREE.Mesh(new THREE.ConeGeometry(radius, height, 6), material);
      cone.position.y = 0.25 + height / 2;
      this.flames.push(cone);
      this.scene.add(cone);
    });
    for (let i = 0; i < 14; i++) {
      const ember = new THREE.Mesh(new THREE.OctahedronGeometry(0.03, 0), flameCore);
      this.embers.push(ember);
      this.scene.add(ember);
    }
    this.fireLight.position.set(0, 1.1, 0);
    this.fireLight.castShadow = true;
    this.fireLight.shadow.mapSize.set(1024, 1024);
    this.fireLight.shadow.bias = -0.004;
    this.fireLight.shadow.radius = 4;
    this.fireLight.decay = 1.6;
    this.fireLight.distance = 16;
    this.moon.position.set(-5, 9, 6);
    this.scene.add(this.fireLight, this.moon, this.hemi);

    SEATS.forEach(([x, z], seat) => {
      const keeper = this.keeper(seat, body, dark);
      keeper.group.position.set(x, 0, z);
      keeper.group.rotation.y = Math.atan2(-x, -z); // face the fire
      this.keepers.push(keeper);
      this.scene.add(keeper.group);
    });
  }

  private pine(x: number, z: number, scale: number): THREE.Group {
    const group = new THREE.Group();
    const trunk = this.mesh(new THREE.CylinderGeometry(0.07, 0.1, 0.5, 5), this.material('dark'));
    trunk.position.y = 0.25;
    group.add(trunk);
    [0, 1, 2].forEach((i) => {
      const tier = this.mesh(new THREE.ConeGeometry(0.62 - i * 0.16, 0.85, 6), this.material('rock'));
      tier.position.y = 0.8 + i * 0.5;
      group.add(tier);
    });
    group.position.set(x, 0, z);
    group.scale.setScalar(scale);
    return group;
  }

  /** One keeper. Each has its own silhouette, so you can tell them apart without color. */
  private keeper(seat: number, body: THREE.Material, dark: THREE.Material): Keeper {
    const group = new THREE.Group();
    const figure = new THREE.Group();
    group.add(figure);
    const add = (geometry: THREE.BufferGeometry, x: number, y: number, z: number, material = body) => {
      const mesh = this.mesh(geometry, material);
      mesh.position.set(x, y, z);
      figure.add(mesh);
      return mesh;
    };
    let eyeY = 1.2;
    let eyeZ = 0.26;
    let eyeGap = 0.11;
    if (seat === 0) {
      // Pip: round, with a tall pointed hat.
      add(new THREE.SphereGeometry(0.45, 9, 7), 0, 0.5, 0).scale.set(1, 1.1, 1);
      add(new THREE.SphereGeometry(0.3, 9, 7), 0, 1.12, 0);
      add(new THREE.ConeGeometry(0.3, 0.62, 7), 0, 1.6, 0, dark);
      eyeY = 1.14;
    } else if (seat === 1) {
      // Bramble: wide and low, with two short horns.
      add(new THREE.CylinderGeometry(0.5, 0.58, 0.8, 8), 0, 0.4, 0);
      add(new THREE.SphereGeometry(0.5, 9, 6, 0, Math.PI * 2, 0, Math.PI / 2), 0, 0.8, 0);
      add(new THREE.ConeGeometry(0.1, 0.3, 5), -0.26, 1.33, 0, dark).rotation.z = 0.35;
      add(new THREE.ConeGeometry(0.1, 0.3, 5), 0.26, 1.33, 0, dark).rotation.z = -0.35;
      eyeY = 0.92;
      eyeZ = 0.46;
      eyeGap = 0.15;
    } else if (seat === 2) {
      // Sorrel: tall and thin, with a scarf.
      add(new THREE.CapsuleGeometry(0.27, 0.95, 3, 8), 0, 0.75, 0);
      add(new THREE.SphereGeometry(0.27, 9, 7), 0, 1.68, 0);
      add(new THREE.TorusGeometry(0.25, 0.08, 5, 9), 0, 1.4, 0, dark).rotation.x = Math.PI / 2;
      eyeY = 1.72;
      eyeZ = 0.23;
      eyeGap = 0.1;
    } else {
      // Tock: boxy, with an antenna.
      add(new THREE.BoxGeometry(0.72, 0.74, 0.6), 0, 0.42, 0);
      add(new THREE.BoxGeometry(0.54, 0.42, 0.48), 0, 1.04, 0);
      add(new THREE.CylinderGeometry(0.02, 0.02, 0.3, 4), 0, 1.4, 0, dark);
      add(new THREE.SphereGeometry(0.06, 6, 5), 0, 1.57, 0, dark);
      eyeY = 1.07;
      eyeZ = 0.25;
      eyeGap = 0.12;
    }
    [-1, 1].forEach((side) => {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.045, 6, 5), dark);
      eye.position.set(side * eyeGap, eyeY, eyeZ);
      figure.add(eye);
    });

    // The lantern, held out to the keeper's left: a frame, a shutter, and a core that glows.
    const lantern = new THREE.Group();
    lantern.position.set(-0.62, 0.62, 0.3);
    const core = new THREE.MeshStandardMaterial({ roughness: 0.6 });
    const coreMesh = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.26, 0.2), core);
    const shutter = this.mesh(new THREE.BoxGeometry(0.25, 0.3, 0.25), dark, false);
    const cap = this.mesh(new THREE.ConeGeometry(0.2, 0.13, 4), dark, false);
    cap.position.y = 0.21;
    cap.rotation.y = Math.PI / 4;
    const base = this.mesh(new THREE.BoxGeometry(0.27, 0.05, 0.27), dark, false);
    base.position.y = -0.16;
    const handle = this.mesh(new THREE.TorusGeometry(0.09, 0.015, 4, 8), dark, false);
    handle.position.y = 0.33;
    lantern.add(coreMesh, shutter, cap, base, handle);
    const glow = new THREE.PointLight(undefined, 0, 4.5, 1.8);
    lantern.add(glow);
    figure.add(lantern);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.85, 0.035, 5, 28),
      new THREE.MeshBasicMaterial(),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.03;
    group.add(ring);

    return { group, figure, core, shutter, glow, ring, lanternAnchor: lantern, headTop: HEAD_HEIGHTS[seat] };
  }

  /** Read the colors again, for example when the theme changes. */
  setPalette(palette: Palette) {
    this.palette = palette;
    const set = (name: string, color: string) => this.materials[name]?.color.setStyle(color);
    set('ground', palette.ground);
    set('rock', palette.rock);
    set('body', palette.body);
    set('dark', palette.dark);
    set('flame', palette.token);
    this.materials.flameCore.color.setStyle(palette.token).lerp(new THREE.Color(palette.light), 0.55);
    this.fireLight.color.setStyle(palette.token);
    this.moon.color.setStyle(palette.light);
    this.hemi.color.setStyle(palette.light);
    this.hemi.groundColor.setStyle(palette.rock);
    for (const keeper of this.keepers) {
      (keeper.ring.material as THREE.MeshBasicMaterial).color.setStyle(palette.light);
      keeper.glow.color.setStyle(palette.token);
    }
  }

  resize(width: number, height: number, pixelRatio: number) {
    this.width = Math.max(1, width);
    this.height = Math.max(1, height);
    this.renderer.setPixelRatio(Math.min(2, pixelRatio));
    this.renderer.setSize(this.width, this.height, false);
    this.camera.aspect = this.width / this.height;
    // A narrow canvas needs the camera further back to keep the whole circle in view.
    this.camera.fov = this.camera.aspect < 1.15 ? 40 : 30;
    this.camera.updateProjectionMatrix();
  }

  draw(state: WorldState): Projection {
    const { t } = state;
    const narrow = this.camera.aspect < 1.15;
    const distance = narrow ? 15.5 : 16.5;
    const azimuth = state.azimuth + Math.sin(t * 0.21) * 0.07;
    const elevation = narrow ? 0.5 : 0.42;
    this.camera.position.set(
      Math.sin(azimuth) * Math.cos(elevation) * distance,
      Math.sin(elevation) * distance + 0.6,
      Math.cos(azimuth) * Math.cos(elevation) * distance,
    );
    this.camera.lookAt(0, 0.75, 0);

    // The flame breathes with a few sines of the scene time, so the same t gives the same fire.
    const flicker = 0.5 + 0.2 * Math.sin(t * 7.3) + 0.15 * Math.sin(t * 12.1 + 1) + 0.15 * Math.sin(t * 3.7 + 2);
    this.flames.forEach((cone, i) => {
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
    this.fireLight.intensity = 26 + 9 * flicker;
    this.moon.intensity = 0.55;
    this.hemi.intensity = 0.5;

    state.keepers.forEach((keeperState, seat) => {
      const keeper = this.keepers[seat];
      if (!keeper) return;
      const hop = Math.sin(Math.PI * Math.min(1, Math.max(0, keeperState.hop)));
      keeper.figure.position.y = hop * 0.42;
      keeper.figure.rotation.x = keeperState.lean * 0.16;
      keeper.figure.scale.set(1 - hop * 0.05, 1 + hop * 0.08, 1 - hop * 0.05);
      keeper.ring.visible = keeperState.selected;
      const { core, shutter, glow } = keeper;
      shutter.visible = keeperState.lantern === 'shut';
      if (keeperState.lantern === 'lit') {
        core.color.setStyle(this.palette.token);
        core.emissive.setStyle(this.palette.token);
        core.emissiveIntensity = 2.4 + 0.3 * Math.sin(t * 6 + seat);
        glow.intensity = 5;
      } else {
        core.color.setStyle(this.palette.dark);
        core.emissive.setStyle(this.palette.dark);
        core.emissiveIntensity = 0;
        glow.intensity = 0;
      }
    });

    this.renderer.render(this.scene, this.camera);

    const project = (x: number, y: number, z: number): ScreenPoint => {
      const v = new THREE.Vector3(x, y, z).project(this.camera);
      return { x: ((v.x + 1) / 2) * this.width, y: ((1 - v.y) / 2) * this.height };
    };
    const lanternWorld = new THREE.Vector3();
    return {
      heads: SEATS.map(([x, z], seat) =>
        project(x, HEAD_HEIGHTS[seat] + this.keepers[seat].figure.position.y + 0.15, z),
      ),
      feet: SEATS.map(([x, z]) => project(x, -0.05, z)),
      lanterns: this.keepers.map((keeper) => {
        keeper.lanternAnchor.getWorldPosition(lanternWorld);
        return project(lanternWorld.x, lanternWorld.y, lanternWorld.z);
      }),
      fire: project(0, 1.3, 0),
    };
  }

  dispose() {
    this.scene.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        object.geometry.dispose();
        const material = object.material as THREE.Material | THREE.Material[];
        (Array.isArray(material) ? material : [material]).forEach((m) => m.dispose());
      }
    });
    this.renderer.dispose();
  }
}

/** True when this browser can give us a WebGL context. Without one the page shows a flat table. */
export function hasWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'));
  } catch {
    return false;
  }
}
