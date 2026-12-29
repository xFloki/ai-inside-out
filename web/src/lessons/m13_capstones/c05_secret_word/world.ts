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

export interface KeeperState {
  /** 0 to 1: how far through its little jump the keeper is. */
  hop: number;
  /** 0 to 1: how far the lantern's shutter is open. */
  open: number;
  /** Whether there is a light inside: the lit were told the secret word. */
  lit: boolean;
  /** A ring on the ground under the keeper the inspector is showing. */
  selected: boolean;
  /** Seat this keeper is looking at, and 0 to 1 how far it has turned toward it. */
  lookAt: number | null;
  look: number;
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
  /** The middle of each keeper, where vote arrows start and end. */
  chests: ScreenPoint[];
  fire: ScreenPoint;
}

/** Where the four keepers stand, in seat order: an arc behind the fire, open to the viewer. */
export const SEATS: readonly [number, number][] = [
  [-2.75, 0.75],
  [-1.3, -1.35],
  [1.3, -1.35],
  [2.75, 0.75],
];

const HEAD_HEIGHTS = [1.95, 1.75, 2.45, 1.95];
/** Rest direction of each keeper: toward the fire, turned a little toward the viewer. */
const REST = [0.8, 0.45, -0.45, -0.8];

const UP = new THREE.Vector3(0, 1, 0);

/** Keep a keeper's face toward the viewer's half, so the eyes stay visible when it turns. */
function clampTurn(angle: number): number {
  return Math.min(1.45, Math.max(-1.45, angle));
}

/** A repeatable number in [0, 1) for decoration, so the island looks the same on every visit. */
function hash(n: number): number {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

interface Keeper {
  group: THREE.Group;
  eyes: THREE.Mesh[];
  figure: THREE.Group;
  core: THREE.MeshStandardMaterial;
  shutter: THREE.Mesh;
  glow: THREE.PointLight;
  ring: THREE.Mesh;
}

export class World {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  private keepers: Keeper[] = [];
  private flames: THREE.Mesh[] = [];
  private embers: THREE.Mesh[] = [];
  private stars!: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private moonBall!: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private fireLight = new THREE.PointLight();
  private moon = new THREE.DirectionalLight();
  private hemi = new THREE.HemisphereLight();
  private materials: Record<string, THREE.MeshStandardMaterial> = {};
  private eyeMaterial?: THREE.MeshBasicMaterial;
  private width = 1;
  private height = 1;
  private palette: Palette;

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.palette = palette;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.1;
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
    const dark = this.material('dark');

    // The island: a flat top, a rim, and a rough underside so it reads as floating.
    const top = this.mesh(new THREE.CylinderGeometry(4.5, 4.2, 0.45, 13), ground, false);
    top.position.y = -0.225;
    const under = this.mesh(new THREE.ConeGeometry(4.2, 3.2, 13), rock, false);
    under.rotation.x = Math.PI;
    under.position.y = -2.05;
    this.scene.add(top, under);
    for (let i = 0; i < 5; i++) {
      const chunk = this.mesh(new THREE.DodecahedronGeometry(0.35 + hash(i) * 0.5, 0), rock, false);
      const angle = hash(i + 10) * Math.PI * 2;
      chunk.position.set(
        Math.cos(angle) * 5.6,
        -1.2 - hash(i + 20) * 1.4,
        Math.sin(angle) * 4.4 - 0.6,
      );
      chunk.rotation.set(hash(i + 30) * 3, hash(i + 40) * 3, 0);
      this.scene.add(chunk);
    }

    // Pines behind the keepers, stones and grass around the rim. The viewer's side stays open.
    const pines: [number, number, number][] = [
      [-3.5, -1.5, 1.15],
      [-2.4, -2.9, 1.45],
      [0.1, -3.5, 1.25],
      [2.7, -2.7, 1.5],
      [3.6, -1.1, 0.95],
    ];
    for (const [x, z, scale] of pines) this.scene.add(this.pine(x, z, scale));
    for (let i = 0; i < 9; i++) {
      const angle = (i / 9) * Math.PI * 2 + 0.5;
      const radius = 3.75 + hash(i + 50) * 0.4;
      const stone = this.mesh(new THREE.DodecahedronGeometry(0.12 + hash(i + 60) * 0.2, 0), rock);
      stone.position.set(Math.cos(angle) * radius, 0.08, Math.sin(angle) * radius);
      stone.rotation.set(hash(i + 70) * 3, hash(i + 80) * 3, 0);
      this.scene.add(stone);
    }
    for (let i = 0; i < 46; i++) {
      const angle = hash(i + 200) * Math.PI * 2;
      const radius = 1.5 + hash(i + 250) * 2.7;
      const x = Math.cos(angle) * radius;
      const z = Math.sin(angle) * radius;
      if (SEATS.some(([sx, sz]) => Math.hypot(sx - x, sz - z) < 0.75)) continue;
      const blade = this.mesh(
        new THREE.ConeGeometry(0.035, 0.2 + hash(i + 300) * 0.16, 3),
        this.material('leaf'),
        false,
      );
      blade.position.set(x, 0.1, z);
      blade.rotation.set((hash(i + 350) - 0.5) * 0.5, hash(i) * 3, (hash(i + 400) - 0.5) * 0.5);
      this.scene.add(blade);
    }

    // The sky: a moon and a handful of stars, far enough away not to move when you turn the island.
    const starPositions: number[] = [];
    for (let i = 0; i < 110; i++) {
      const angle = (hash(i + 500) - 0.5) * 2.4;
      starPositions.push(Math.sin(angle) * 30, 1 + hash(i + 550) * 15, -Math.cos(angle) * 30);
    }
    const starGeometry = new THREE.BufferGeometry();
    starGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starPositions, 3));
    this.stars = new THREE.Points(
      starGeometry,
      new THREE.PointsMaterial({ size: 0.13, transparent: true, opacity: 0.75 }),
    );
    this.moonBall = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.1, 1),
      new THREE.MeshBasicMaterial(),
    );
    this.moonBall.position.set(-7.5, 3.5, -24);
    this.scene.add(this.stars, this.moonBall);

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
    this.moon.position.set(-6, 8, 5);
    this.scene.add(this.fireLight, this.moon, this.hemi);

    SEATS.forEach(([x, z], seat) => {
      const keeper = this.keeper(seat);
      keeper.group.position.set(x, 0, z);
      keeper.group.rotation.y = REST[seat];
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
      const tier = this.mesh(
        new THREE.ConeGeometry(0.62 - i * 0.16, 0.85, 6),
        this.material('rock'),
      );
      tier.position.y = 0.8 + i * 0.5;
      group.add(tier);
    });
    group.position.set(x, 0, z);
    group.scale.setScalar(scale);
    return group;
  }

  /**
   * One keeper: a cloak, a hood with a dark face and two bright eyes, and a lantern held in
   * front. Each has its own silhouette, so you can tell them apart without color.
   */
  private keeper(seat: number): Keeper {
    const cloak = this.material(`cloak${seat}`);
    const trim = this.material('dark');
    const face = this.material('face', { roughness: 1 });
    const eye = (this.eyeMaterial ??= new THREE.MeshBasicMaterial());
    const group = new THREE.Group();
    const figure = new THREE.Group();
    group.add(figure);
    const add = (
      geometry: THREE.BufferGeometry,
      x: number,
      y: number,
      z: number,
      material: THREE.Material = cloak,
    ) => {
      const mesh = this.mesh(geometry, material);
      mesh.position.set(x, y, z);
      figure.add(mesh);
      return mesh;
    };
    // Where the face sits: height, how far forward, radius, and the gap between the eyes.
    let headY = 1.1;
    let headZ = 0.13;
    let faceR = 0.24;
    let gap = 0.1;
    if (seat === 0) {
      // Pip: small, with a tall pointed hood that flops to one side.
      add(new THREE.ConeGeometry(0.58, 1.25, 9), 0, 0.62, 0);
      add(new THREE.SphereGeometry(0.36, 10, 8), 0, 1.1, 0);
      add(new THREE.ConeGeometry(0.33, 0.62, 9), 0.05, 1.52, -0.04).rotation.z = -0.22;
      add(new THREE.SphereGeometry(0.07, 7, 5), 0.13, 1.84, -0.04, trim);
    } else if (seat === 1) {
      // Bramble: wide and low, with two horns.
      add(new THREE.CylinderGeometry(0.5, 0.74, 0.95, 10), 0, 0.48, 0);
      add(new THREE.SphereGeometry(0.53, 11, 8), 0, 0.98, 0).scale.set(1, 0.88, 0.95);
      add(new THREE.ConeGeometry(0.11, 0.42, 6), -0.34, 1.5, 0, trim).rotation.z = 0.45;
      add(new THREE.ConeGeometry(0.11, 0.42, 6), 0.34, 1.5, 0, trim).rotation.z = -0.45;
      headY = 1.0;
      headZ = 0.25;
      faceR = 0.33;
      gap = 0.14;
    } else if (seat === 2) {
      // Sorrel: tall and thin, with a scarf and a pointed crown.
      add(new THREE.CylinderGeometry(0.24, 0.5, 1.6, 9), 0, 0.8, 0);
      add(new THREE.SphereGeometry(0.33, 10, 8), 0, 1.8, 0);
      add(new THREE.TorusGeometry(0.27, 0.1, 6, 11), 0, 1.47, 0, trim).rotation.x = Math.PI / 2;
      add(new THREE.BoxGeometry(0.14, 0.52, 0.07), 0.2, 1.2, 0.27, trim).rotation.z = 0.12;
      add(new THREE.ConeGeometry(0.2, 0.3, 6), 0, 2.18, -0.02);
      headY = 1.8;
      headZ = 0.12;
      faceR = 0.23;
      gap = 0.09;
    } else {
      // Tock: boxy, with an antenna.
      add(new THREE.CylinderGeometry(0.42, 0.62, 0.85, 4, 1, false, Math.PI / 4), 0, 0.43, 0);
      add(new THREE.BoxGeometry(0.74, 0.58, 0.62), 0, 1.14, 0);
      add(new THREE.CylinderGeometry(0.022, 0.022, 0.34, 5), 0.18, 1.58, 0, trim);
      add(new THREE.SphereGeometry(0.075, 7, 6), 0.18, 1.77, 0, trim);
      headY = 1.14;
      gap = 0.13;
    }
    if (seat === 3) {
      add(new THREE.BoxGeometry(0.58, 0.36, 0.05), 0, headY, 0.31, face);
    } else {
      const disc = add(new THREE.SphereGeometry(faceR, 11, 8), 0, headY - 0.01, headZ, face);
      disc.scale.set(1.05, 0.9, 1);
    }
    const eyeZ = seat === 3 ? 0.35 : headZ + faceR * 0.93;
    const eyes = [-1, 1].map((side) => {
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 6), eye);
      mesh.position.set(side * gap, headY + 0.02, eyeZ);
      figure.add(mesh);
      return mesh;
    });

    // The lantern: a frame, a sliding shutter, and a core that glows when the keeper is lit.
    const lantern = new THREE.Group();
    const wide = seat === 1 ? 0.78 : 0.62;
    lantern.position.set(seat < 2 ? wide : -wide, 0.62, 0.42);
    const core = new THREE.MeshStandardMaterial({ roughness: 0.6 });
    const coreMesh = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.3, 0.22), core);
    const metal = this.material('metal', { metalness: 0.3, roughness: 0.6 });
    const shutter = this.mesh(new THREE.BoxGeometry(0.29, 0.34, 0.29), metal, false);
    const cap = this.mesh(new THREE.ConeGeometry(0.25, 0.16, 4), metal, false);
    cap.position.y = 0.26;
    cap.rotation.y = Math.PI / 4;
    const base = this.mesh(new THREE.BoxGeometry(0.33, 0.06, 0.33), metal, false);
    base.position.y = -0.19;
    const handle = this.mesh(new THREE.TorusGeometry(0.1, 0.018, 5, 10), metal, false);
    handle.position.y = 0.4;
    lantern.add(coreMesh, shutter, cap, base, handle);
    const glow = new THREE.PointLight(undefined, 0, 4, 1.7);
    glow.position.z = 0.25;
    lantern.add(glow);
    figure.add(lantern);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.95, 0.03, 5, 36),
      new THREE.MeshBasicMaterial(),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.04;
    group.add(ring);

    return { group, figure, eyes, core, shutter, glow, ring };
  }

  /** Read the colors again, for example when the theme changes. */
  setPalette(palette: Palette) {
    this.palette = palette;
    const set = (name: string, color: string) => this.materials[name]?.color.setStyle(color);
    const mix = (from: string, to: string, amount: number) =>
      `#${new THREE.Color().setStyle(from).lerp(new THREE.Color().setStyle(to), amount).getHexString()}`;
    set('ground', mix(palette.rock, palette.dim, 0.45));
    set('rock', mix(palette.rock, palette.dim, 0.2));
    set('leaf', mix(palette.rock, palette.dim, 0.55));
    set('dark', palette.rock);
    set('metal', palette.dim);
    set('face', palette.dark);
    // Same cloth, four shades: identity comes from the silhouette and the name tag.
    [0.5, 0.1, 0.7, 0.3].forEach((amount, seat) =>
      set(`cloak${seat}`, mix(palette.dim, palette.light, amount)),
    );
    this.eyeMaterial?.color.setStyle(palette.light);
    this.stars.material.color.setStyle(palette.light);
    this.moonBall.material.color.setStyle(mix(palette.light, palette.dim, 0.25));
    set('flame', palette.token);
    this.materials.flameCore.color.setStyle(mix(palette.token, palette.light, 0.65));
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
    this.camera.fov = this.camera.aspect < 1.25 ? 41 : 31;
    this.camera.updateProjectionMatrix();
  }

  draw(state: WorldState): Projection {
    const { t } = state;
    const narrow = this.camera.aspect < 1.25;
    const distance = narrow ? 13.2 : 11.6;
    const azimuth = state.azimuth + Math.sin(t * 0.21) * 0.06;
    const elevation = 0.31;
    this.camera.position.set(
      Math.sin(azimuth) * Math.cos(elevation) * distance,
      Math.sin(elevation) * distance + 0.6,
      Math.cos(azimuth) * Math.cos(elevation) * distance,
    );
    this.camera.lookAt(0, 1.2, -0.4);
    // The sky turns with the camera.
    this.stars.rotation.y = azimuth;
    this.moonBall.position.set(-7.5, 3.5, -24).applyAxisAngle(UP, azimuth);

    // The flame breathes with a few sines of the scene time, so the same t gives the same fire.
    const flicker =
      0.5 + 0.2 * Math.sin(t * 7.3) + 0.15 * Math.sin(t * 12.1 + 1) + 0.15 * Math.sin(t * 3.7 + 2);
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
    this.fireLight.intensity = 30 + 11 * flicker;
    this.moon.intensity = 0.95;
    this.hemi.intensity = 0.7;

    state.keepers.forEach((keeperState, seat) => {
      const keeper = this.keepers[seat];
      if (!keeper) return;
      const hop = Math.sin(Math.PI * Math.min(1, Math.max(0, keeperState.hop)));
      keeper.figure.position.y = hop * 0.42;
      keeper.figure.rotation.x = 0.03 * Math.sin(t * 1.3 + seat * 1.9); // breathing
      keeper.figure.scale.set(1 - hop * 0.06, 1 + hop * 0.09, 1 - hop * 0.06);
      let turn = REST[seat];
      if (keeperState.lookAt !== null && keeperState.lookAt !== seat) {
        const [x, z] = SEATS[seat];
        const [tx, tz] = SEATS[keeperState.lookAt];
        const toward = Math.atan2(tx - x, tz - z);
        turn += (clampTurn(toward) - turn) * 0.75 * keeperState.look;
      }
      keeper.group.rotation.y = turn;
      // A blink every few seconds, at a different moment for each keeper.
      const blink = (t * 0.31 + seat * 0.27) % 1 > 0.965 ? 0.15 : 1;
      keeper.eyes.forEach((mesh) => mesh.scale.set(1, blink * 1.25, 0.6));
      keeper.ring.visible = keeperState.selected;

      const { core, shutter, glow } = keeper;
      const open = Math.min(1, Math.max(0, keeperState.open));
      shutter.scale.y = Math.max(0.02, 1 - open);
      shutter.position.y = 0.17 * open; // slides up under the cap
      shutter.visible = open < 0.98;
      const light = keeperState.lit ? open : 0;
      core.color.setStyle(keeperState.lit ? this.palette.token : this.palette.dark);
      core.emissive.setStyle(keeperState.lit ? this.palette.token : this.palette.dark);
      core.emissiveIntensity = light * (2.6 + 0.3 * Math.sin(t * 6 + seat));
      glow.intensity = light * 9;
    });

    this.renderer.render(this.scene, this.camera);

    const project = (x: number, y: number, z: number): ScreenPoint => {
      const v = new THREE.Vector3(x, y, z).project(this.camera);
      return { x: ((v.x + 1) / 2) * this.width, y: ((1 - v.y) / 2) * this.height };
    };
    return {
      heads: SEATS.map(([x, z], seat) =>
        project(x, HEAD_HEIGHTS[seat] + this.keepers[seat].figure.position.y + 0.12, z),
      ),
      feet: SEATS.map(([x, z]) => project(x, -0.02, z + 0.62)),
      chests: SEATS.map(([x, z]) => project(x, 0.8, z)),
      fire: project(0, 1.3, 0),
    };
  }

  dispose() {
    this.scene.traverse((object) => {
      if (object instanceof THREE.Mesh || object instanceof THREE.Points) {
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
