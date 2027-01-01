/**
 * The island: a small Three.js world with a fire and four lantern keepers.
 *
 * `IslandWorld.draw(state)` renders one frame and returns where things landed on screen,
 * so the component can place name tags, speech bubbles and vote arrows as ordinary
 * DOM on top of the canvas. The picture depends only on `state`: no clock, no
 * random numbers. That is what lets the scene be scrubbed and captured.
 *
 * The renderer, the fire, the pines and the keepers' bodies come from src/games/. This file
 * imports three, so the component loads it with a dynamic import.
 */
import * as THREE from 'three';
import { hash } from '@/games/hash';
import { KEEPER_HEIGHTS, Keeper, type Kind } from '@/games/keeper';
import type { Palette } from '@/games/palette';
import { CampFire, dots, pine, shaded } from '@/games/scenery';
import { World, mix, type Spot } from '@/games/world';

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

export interface IslandState {
  /** Scene time in seconds. Drives the flame, the embers and a slow camera sway. */
  t: number;
  keepers: KeeperState[];
  /** Extra camera angle in radians, from dragging. */
  azimuth: number;
}

export interface Projection {
  heads: Spot[];
  feet: Spot[];
  /** The middle of each keeper, where vote arrows start and end. */
  chests: Spot[];
  fire: Spot;
}

/** Where the four keepers stand, in seat order: an arc behind the fire, open to the viewer. */
export const SEATS: readonly [number, number][] = [
  [-2.75, 0.75],
  [-1.3, -1.35],
  [1.3, -1.35],
  [2.75, 0.75],
];

/** Rest direction of each keeper: toward the fire, turned a little toward the viewer. */
const REST = [0.8, 0.45, -0.45, -0.8];

/** Narrower than this, for its height, is a phone. */
const NARROW = 1.25;
const UP = new THREE.Vector3(0, 1, 0);

/** Keep a keeper's face toward the viewer's half, so the eyes stay visible when it turns. */
function clampTurn(angle: number): number {
  return Math.min(1.45, Math.max(-1.45, angle));
}

/** What a keeper of the island has besides its body: a lantern, and a ring under it. */
interface Seat {
  keeper: Keeper;
  core: THREE.MeshStandardMaterial;
  shutter: THREE.Mesh;
  glow: THREE.PointLight;
  ring: THREE.Mesh;
}

export class IslandWorld extends World {
  private seats: Seat[] = [];
  private stars!: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private moonBall!: THREE.Mesh;
  private fire!: CampFire;
  private moon = new THREE.DirectionalLight();
  private hemi = new THREE.HemisphereLight();

  constructor(canvas: HTMLCanvasElement) {
    // A narrow canvas needs the camera further back to keep the whole circle in view.
    const fov = (aspect: number) => (aspect < NARROW ? 41 : 31);
    super(canvas, { fov, far: 100, exposure: 1.1, shadows: true, clear: true });
  }

  protected build() {
    const ground = this.solid('ground');
    const rock = this.solid('rock');
    const dark = this.solid('dark');

    // The island: a flat top, a rim, and a rough underside so it reads as floating.
    const top = shaded(new THREE.CylinderGeometry(4.5, 4.2, 0.45, 13), ground, false);
    top.position.y = -0.225;
    const under = shaded(new THREE.ConeGeometry(4.2, 3.2, 13), rock, false);
    under.rotation.x = Math.PI;
    under.position.y = -2.05;
    this.scene.add(top, under);
    for (let i = 0; i < 5; i++) {
      const chunk = shaded(new THREE.DodecahedronGeometry(0.35 + hash(i) * 0.5, 0), rock, false);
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
    for (const [x, z, scale] of pines) {
      const tree = pine(dark, rock);
      tree.position.set(x, 0, z);
      tree.scale.setScalar(scale);
      this.scene.add(tree);
    }
    for (let i = 0; i < 9; i++) {
      const angle = (i / 9) * Math.PI * 2 + 0.5;
      const radius = 3.75 + hash(i + 50) * 0.4;
      const stone = shaded(new THREE.DodecahedronGeometry(0.12 + hash(i + 60) * 0.2, 0), rock);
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
      const blade = shaded(
        new THREE.ConeGeometry(0.035, 0.2 + hash(i + 300) * 0.16, 3),
        this.solid('leaf'),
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
    this.stars = dots(starPositions, { size: 0.13, transparent: true, opacity: 0.75 });
    this.moonBall = new THREE.Mesh(new THREE.IcosahedronGeometry(1.1, 1), this.flat('moon'));
    this.moonBall.position.set(-7.5, 3.5, -24);
    this.scene.add(this.stars, this.moonBall);

    this.fire = new CampFire(rock, dark);
    this.moon.position.set(-6, 8, 5);
    this.moon.intensity = 0.95;
    this.hemi.intensity = 0.7;
    this.scene.add(this.fire.group, this.moon, this.hemi);

    SEATS.forEach(([x, z], kind) => {
      const seat = this.seat(kind as Kind);
      seat.keeper.group.position.set(x, 0, z);
      this.seats.push(seat);
      this.scene.add(seat.keeper.group);
    });
  }

  /** A keeper with a lantern held in front. */
  private seat(kind: Kind): Seat {
    const keeper = new Keeper(kind, {
      cloak: this.solid(`cloak${kind}`),
      trim: this.solid('dark'),
      face: this.solid('face', { roughness: 1 }),
      eye: this.flat('eye'),
    });

    // The lantern: a frame, a sliding shutter, and a core that glows when the keeper is lit.
    const lantern = new THREE.Group();
    const wide = kind === 1 ? 0.78 : 0.62;
    lantern.position.set(kind < 2 ? wide : -wide, 0.62, 0.42);
    const core = new THREE.MeshStandardMaterial({ roughness: 0.6 });
    const coreMesh = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.3, 0.22), core);
    const metal = this.solid('metal', { metalness: 0.3, roughness: 0.6 });
    const shutter = shaded(new THREE.BoxGeometry(0.29, 0.34, 0.29), metal, false);
    const cap = shaded(new THREE.ConeGeometry(0.25, 0.16, 4), metal, false);
    cap.position.y = 0.26;
    cap.rotation.y = Math.PI / 4;
    const base = shaded(new THREE.BoxGeometry(0.33, 0.06, 0.33), metal, false);
    base.position.y = -0.19;
    const handle = shaded(new THREE.TorusGeometry(0.1, 0.018, 5, 10), metal, false);
    handle.position.y = 0.4;
    lantern.add(coreMesh, shutter, cap, base, handle);
    const glow = new THREE.PointLight(undefined, 0, 4, 1.7);
    glow.position.z = 0.25;
    lantern.add(glow);
    keeper.figure.add(lantern);

    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.95, 0.03, 5, 36), this.flat('ring'));
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.04;
    keeper.group.add(ring);

    return { keeper, core, shutter, glow, ring };
  }

  protected paint(p: Palette) {
    const set = (name: string, color: string) => this.solid(name).color.set(color);
    const shade = (from: string, to: string, amount: number) =>
      `#${mix(from, to, amount).getHexString()}`;
    set('ground', shade(p.rock, p.dim, 0.45));
    set('rock', shade(p.rock, p.dim, 0.2));
    set('leaf', shade(p.rock, p.dim, 0.55));
    set('dark', p.rock);
    set('metal', p.dim);
    set('face', p.dark);
    // Same cloth, four shades: identity comes from the silhouette and the name tag.
    [0.5, 0.1, 0.7, 0.3].forEach((amount, kind) =>
      set(`cloak${kind}`, shade(p.dim, p.light, amount)),
    );
    this.flat('eye').color.set(p.light);
    this.flat('ring').color.set(p.light);
    this.flat('moon').color.set(shade(p.light, p.dim, 0.25));
    this.stars.material.color.set(p.light);
    this.fire.paint(p);
    this.moon.color.set(p.light);
    this.hemi.color.set(p.light);
    this.hemi.groundColor.set(p.rock);
    for (const { glow } of this.seats) glow.color.set(p.token);
  }

  draw(state: IslandState): Projection {
    const { t } = state;
    const narrow = this.camera.aspect < NARROW;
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

    this.fire.burn(t);

    state.keepers.forEach((keeperState, seat) => {
      if (!this.seats[seat]) return;
      const { keeper, core, shutter, glow, ring } = this.seats[seat];
      keeper.pose(t, keeperState.hop, seat);
      let turn = REST[seat];
      if (keeperState.lookAt !== null && keeperState.lookAt !== seat) {
        const [x, z] = SEATS[seat];
        const [tx, tz] = SEATS[keeperState.lookAt];
        const toward = Math.atan2(tx - x, tz - z);
        turn += (clampTurn(toward) - turn) * 0.75 * keeperState.look;
      }
      keeper.group.rotation.y = turn;
      ring.visible = keeperState.selected;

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

    this.render();

    return {
      heads: SEATS.map(([x, z], seat) =>
        this.spot(x, KEEPER_HEIGHTS[seat] + this.seats[seat].keeper.figure.position.y + 0.12, z),
      ),
      feet: SEATS.map(([x, z]) => this.spot(x, -0.02, z + 0.62)),
      chests: SEATS.map(([x, z]) => this.spot(x, 0.8, z)),
      fire: this.spot(0, 1.3, 0),
    };
  }
}
