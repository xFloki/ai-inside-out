/**
 * The dungeon in Three.js, seen from above and behind. `load` builds the walls of a dungeon and
 * `draw` renders one frame: every figure slides to the cell where the game says it is. This file is
 * the only one here that imports three, and the page loads it with a dynamic import.
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createRng } from '../../lib/core/rng.ts';
import { spot, stateOf, type Dungeon, type Event, type Game, type Kind } from './game';
import { COLS, ROWS, STEPS } from './map';

export interface Palette {
  dark: string;
  edge: string;
  light: string;
  dim: string;
  you: string;
  foe: string;
  gem: string;
  potion: string;
  exit: string;
  barrel: string;
}
/** What the walls and the floor look like. It changes nothing in the game. */
export type Theme = 'castle' | 'cave' | 'ruins';
interface Figure {
  group: THREE.Group;
  body: THREE.MeshStandardMaterial;
  /** Where it lunges, and how much of the lunge is left. */
  dx: number;
  dz: number;
  lunge: number;
  flash: number;
}
interface Spark {
  mesh: THREE.Mesh;
  v: THREE.Vector3;
  left: number;
}
/** Something that grows and fades: a blast, an arrow, a puff. */
interface Passing {
  object: THREE.Object3D;
  material: THREE.Material & { opacity: number };
  left: number;
  time: number;
  step: (done: number) => void;
}
interface TrapModel {
  /** The spikes, or the flames. */
  moving: THREE.Object3D[];
  warning: THREE.MeshBasicMaterial;
}

const mixed = (a: string, b: string, t: number) =>
  new THREE.Color().setStyle(a).lerp(new THREE.Color().setStyle(b), t);

/** A soft round glow, drawn once and tinted wherever something shines. */
function haloTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 64;
  const ctx = canvas.getContext('2d')!;
  const fade = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  for (const [stop, alpha] of [
    [0, 0.9],
    [0.25, 0.4],
    [0.6, 0.1],
    [1, 0],
  ] as const)
    fade.addColorStop(stop, `color-mix(in srgb, white ${alpha * 100}%, transparent)`);
  ctx.fillStyle = fade;
  ctx.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(canvas);
}

export class DungeonWorld {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(42, 1, 0.1, 80);
  private palette: Palette;
  /** Everything that belongs to one dungeon. Emptied by `load`. */
  private level = new THREE.Group();
  private figures = new Map<number, Figure>();
  private hero!: Figure;
  private things = new Map<number, THREE.Object3D>();
  private sparks: Spark[] = [];
  private lamp = new THREE.PointLight();
  private gate = new THREE.PointLight();
  private hemi = new THREE.HemisphereLight();
  private moon = new THREE.DirectionalLight();
  private look = new THREE.Vector3();
  private shake = 0;
  private traps: TrapModel[] = [];
  private barrels = new Map<number, THREE.Group>();
  private torches: { flame: THREE.Object3D; at: THREE.Vector3 }[] = [];
  private torchLights = [new THREE.PointLight(), new THREE.PointLight(), new THREE.PointLight()];
  private passing: Passing[] = [];
  private aims = new Map<number, THREE.Mesh>();
  private motes!: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private halo = haloTexture();
  private theme: Theme = 'castle';
  private gear: { sword: THREE.Object3D; shield: THREE.Object3D } | null = null;
  private narrow = false;
  private dungeon: Dungeon | null = null;

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.palette = palette;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.3;
    this.renderer.shadowMap.enabled = true;
    this.moon.castShadow = true;
    this.moon.shadow.mapSize.set(1024, 1024);
    const cam = this.moon.shadow.camera;
    [cam.left, cam.right, cam.top, cam.bottom, cam.far] = [-16, 16, 12, -12, 50];
    this.moon.position.set(COLS / 2 - 7, 18, ROWS / 2 - 5);
    this.moon.target.position.set(COLS / 2, 0, ROWS / 2);
    this.scene.add(this.level, this.lamp, this.gate, this.hemi, this.moon, this.moon.target);
    this.scene.add(...this.torchLights);
    const next = createRng(3);
    const dust = Array.from({ length: 150 }, () => [
      next() * COLS,
      0.4 + next() * 2.4,
      next() * ROWS,
    ]);
    this.motes = new THREE.Points(
      new THREE.BufferGeometry(),
      new THREE.PointsMaterial({ size: 0.045, transparent: true, opacity: 0.5, depthWrite: false }),
    );
    this.motes.geometry.setAttribute('position', new THREE.Float32BufferAttribute(dust.flat(), 3));
    this.scene.add(this.motes);
  }

  setPalette(palette: Palette) {
    this.palette = palette;
    if (this.dungeon) this.load(this.dungeon, this.theme);
  }

  private solid(color: THREE.Color, glow = 0): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({
      color,
      roughness: 0.85,
      flatShading: true,
      emissive: color,
      emissiveIntensity: glow,
    });
  }
  private part(
    to: THREE.Object3D,
    geometry: THREE.BufferGeometry,
    material: THREE.Material,
    [x, y, z]: [number, number, number],
  ) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    to.add(mesh);
    return mesh;
  }

  private clear() {
    this.level.traverse((o) => {
      if (o instanceof THREE.Sprite) o.material.dispose();
      if (!(o instanceof THREE.Mesh)) return;
      o.geometry.dispose();
      for (const m of [o.material].flat()) (m as THREE.Material).dispose();
      if (o instanceof THREE.InstancedMesh) o.dispose();
    });
    this.level.clear();
    this.figures.clear();
    this.things.clear();
    this.barrels.clear();
    this.aims.clear();
    this.sparks = [];
    this.passing = [];
    this.traps = [];
    this.torches = [];
  }
  /** Hundreds of small things that never move become one mesh per material. */
  private bake(still: THREE.Group) {
    still.updateMatrixWorld(true);
    const parts = new Map<THREE.Material, THREE.BufferGeometry[]>();
    still.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const geometry = (o.geometry as THREE.BufferGeometry).clone().applyMatrix4(o.matrixWorld);
      const loose = geometry.index ? geometry.toNonIndexed() : geometry;
      const list = parts.get(o.material as THREE.Material) ?? [];
      list.push(loose);
      parts.set(o.material as THREE.Material, list);
      o.geometry.dispose();
    });
    for (const [material, list] of parts) {
      const mesh = new THREE.Mesh(mergeGeometries(list), material);
      mesh.castShadow = mesh.receiveShadow = true;
      this.level.add(mesh);
      for (const g of list) g.dispose();
    }
  }
  private glow(to: THREE.Object3D, color: THREE.Color, size: number, y: number, z = 0) {
    const sprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: this.halo,
        color,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        transparent: true,
      }),
    );
    sprite.scale.setScalar(size);
    sprite.position.set(0, y, z);
    to.add(sprite);
    return sprite;
  }

  load(dungeon: Dungeon, theme: Theme) {
    this.theme = theme;
    this.clear();
    this.dungeon = dungeon;
    const p = this.palette;
    const next = createRng(5);
    this.scene.background = mixed(p.dark, p.dark, 0);
    this.scene.fog = new THREE.Fog(mixed(p.dark, p.dark, 0), 15, 30);

    // Floor slabs, and walls only where they touch a floor: the rest of the rock stays dark.
    const open = dungeon.floor.map((f, i) => (f ? i : -1)).filter((i) => i >= 0);
    const near = [-COLS - 1, -COLS, 1 - COLS, -1, 1, COLS - 1, COLS, COLS + 1];
    const walls = dungeon.floor
      .map((f, i) => (!f && near.some((d) => dungeon.floor[i + d]) ? i : -1))
      .filter((i) => i >= 0);
    const blocks = (
      cells: number[],
      size: [number, number, number],
      base: THREE.Color,
      tint: THREE.Color,
      height: () => number,
    ) => {
      const mesh = new THREE.InstancedMesh(
        new THREE.BoxGeometry(...size),
        new THREE.MeshStandardMaterial({ roughness: 0.95 }),
        cells.length,
      );
      const matrix = new THREE.Matrix4();
      const color = new THREE.Color();
      cells.forEach((cell, k) => {
        const [x, z] = spot(cell);
        matrix.makeTranslation(x, height(), z);
        mesh.setMatrixAt(k, matrix);
        mesh.setColorAt(k, color.copy(base).lerp(tint, next() * 0.35));
      });
      mesh.castShadow = mesh.receiveShadow = true;
      this.level.add(mesh);
    };
    // Each place has its own stone, all of it mixed from the page's colors.
    const [slab, rock, stone] = {
      castle: [mixed(p.edge, p.dim, 0.5), mixed(p.edge, p.dim, 0.25), mixed(p.dim, p.light, 0.1)],
      cave: [
        mixed(p.edge, p.barrel, 0.2).lerp(mixed(p.dim, p.dim, 0), 0.3),
        mixed(p.edge, p.barrel, 0.26),
        mixed(p.dim, p.barrel, 0.35),
      ],
      ruins: [
        mixed(p.edge, p.exit, 0.035).lerp(mixed(p.dim, p.dim, 0), 0.4),
        mixed(p.edge, p.exit, 0.05),
        mixed(p.dim, p.you, 0.25),
      ],
    }[theme];
    blocks(open, [0.95, 0.2, 0.95], slab, stone, () => -0.1 - next() * 0.03);
    if (theme === 'cave') this.boulders(walls, rock, stone);
    else blocks(walls, [1, 0.8, 1], rock, stone, () => 0.18 + next() * 0.08);
    const still = new THREE.Group();
    this.decorate(dungeon, open, stone, still);
    const grate = { stone: this.solid(stone), dark: this.solid(mixed(p.dark, p.edge, 0.4)) };
    dungeon.traps.forEach((trap) => this.trap(trap, grate, still));
    this.bake(still);
    for (const cell of dungeon.barrels) this.barrel(cell);

    // The way out: an arch with light in it.
    const [ex, ez] = spot(dungeon.exit);
    const arch = new THREE.Group();
    const glow = this.solid(mixed(p.exit, p.light, 0.1), 0.9);
    this.part(arch, new THREE.BoxGeometry(0.16, 1.3, 0.2), this.solid(stone), [-0.4, 0.65, 0]);
    this.part(arch, new THREE.BoxGeometry(0.16, 1.3, 0.2), this.solid(stone), [0.4, 0.65, 0]);
    this.part(arch, new THREE.BoxGeometry(1.05, 0.18, 0.24), this.solid(stone), [0, 1.35, 0]);
    glow.transparent = true;
    glow.opacity = 0.55;
    this.part(arch, new THREE.BoxGeometry(0.64, 1.24, 0.04), glow, [0, 0.64, 0]).castShadow = false;
    // It leans back a little, because you look at it from above.
    arch.rotation.x = -0.55;
    arch.position.set(ex, 0, ez + 0.15);
    this.glow(arch, mixed(p.exit, p.exit, 0), 2.4, 0.7, 0.2);
    this.level.add(arch);
    this.gate.position.set(ex, 1, ez + 0.4);

    for (const [cell, thing] of dungeon.things) {
      const group = new THREE.Group();
      if (thing === 'gem' || thing === 'potion') {
        const color = mixed(p[thing], p.light, 0.1);
        const material = this.solid(color, 0.6);
        this.glow(group, color, 1.1, 0.4);
        if (thing === 'gem')
          this.part(group, new THREE.OctahedronGeometry(0.22), material, [0, 0.4, 0]).scale.y = 1.3;
        else {
          this.part(group, new THREE.SphereGeometry(0.2, 10, 8), material, [0, 0.26, 0]);
          const neck = new THREE.CylinderGeometry(0.07, 0.09, 0.2, 8);
          this.part(group, neck, this.solid(stone), [0, 0.5, 0]);
        }
      } else {
        // A chest. What is in it stays a surprise until you open it.
        const wood = this.solid(mixed(p.foe, p.you, 0.55).lerp(mixed(p.dark, p.dark, 0), 0.6));
        const metal = this.solid(mixed(p.you, p.light, 0.2), 0.35);
        this.part(group, new THREE.BoxGeometry(0.62, 0.3, 0.42), wood, [0, 0.16, 0]);
        const lid = new THREE.CylinderGeometry(0.21, 0.21, 0.62, 8, 1, false, 0, Math.PI);
        this.part(group, lid, wood, [0, 0.31, 0]).rotation.z = Math.PI / 2;
        for (const x of [-0.2, 0.2])
          this.part(group, new THREE.BoxGeometry(0.06, 0.32, 0.45), metal, [x, 0.17, 0]);
        this.part(group, new THREE.BoxGeometry(0.12, 0.14, 0.05), metal, [0, 0.28, 0.22]);
        this.glow(group, mixed(p.you, p.light, 0.3), 1.3, 0.4);
        group.name = 'chest';
      }
      const [x, z] = spot(cell);
      group.position.set(x, 0, z);
      this.things.set(cell, group);
      this.level.add(group);
    }
    for (const m of dungeon.monsters) this.figures.set(m.id, this.monster(m.kind, m.cell));
    this.hero = this.person(dungeon.start);
    const [x, z] = spot(dungeon.start);
    this.look.set(x, 0, z);
    this.shake = 0;
  }

  /** The walls of a cave: lumps of rock, no two alike. */
  private boulders(cells: number[], rock: THREE.Color, tint: THREE.Color) {
    const next = createRng(17);
    const mesh = new THREE.InstancedMesh(
      new THREE.DodecahedronGeometry(0.72, 0),
      new THREE.MeshStandardMaterial({ roughness: 1, flatShading: true }),
      cells.length,
    );
    const matrix = new THREE.Matrix4();
    const turn = new THREE.Quaternion();
    cells.forEach((cell, k) => {
      const [x, z] = spot(cell);
      turn.setFromEuler(new THREE.Euler(next() * 6, next() * 6, next() * 6));
      const size = new THREE.Vector3(
        0.92 + next() * 0.12,
        0.75 + next() * 0.35,
        0.92 + next() * 0.12,
      );
      matrix.compose(new THREE.Vector3(x, 0.05 + next() * 0.12, z), turn, size);
      mesh.setMatrixAt(k, matrix);
      mesh.setColorAt(k, rock.clone().lerp(tint, next() * 0.4));
    });
    mesh.castShadow = mesh.receiveShadow = true;
    this.level.add(mesh);
  }

  /** Torches on the walls you can see, and small things on the floor. */
  private decorate(dungeon: Dungeon, open: number[], stone: THREE.Color, still: THREE.Group) {
    const p = this.palette;
    const next = createRng(dungeon.route * 7 + open.length);
    const busy = new Set([
      dungeon.start,
      dungeon.exit,
      ...dungeon.things.keys(),
      ...dungeon.barrels,
      ...dungeon.traps.flatMap((t) => [t.cell, ...t.over]),
    ]);
    const wood = this.solid(mixed(p.barrel, p.dark, 0.5));
    const fire = this.solid(mixed(p.you, p.foe, 0.35), 1.6);
    for (const cell of open) {
      const [x, z] = spot(cell);
      const wall = cell - COLS;
      if (dungeon.floor[wall] || busy.has(wall) || cell === dungeon.start) continue;
      if (this.torches.some((t) => Math.hypot(t.at.x - x, t.at.z - z) < 4.5)) continue;
      if (next() < 0.35) continue;
      const torch = new THREE.Group();
      const stick = new THREE.CylinderGeometry(0.035, 0.05, 0.4, 6);
      this.part(torch, stick, wood, [0, 0.62, 0]).rotation.x = 0.4;
      const flame = this.part(torch, new THREE.ConeGeometry(0.09, 0.28, 6), fire, [0, 0.94, 0.09]);
      flame.castShadow = false;
      this.glow(torch, mixed(p.you, p.foe, 0.4), 1.7, 0.95, 0.12);
      torch.position.set(x, 0, z - 0.46);
      this.level.add(torch);
      this.torches.push({ flame, at: new THREE.Vector3(x, 1.05, z - 0.2) });
    }

    const pebble = this.solid(stone.clone().lerp(mixed(p.dark, p.dark, 0), 0.25));
    const bone = this.solid(mixed(p.light, p.dim, 0.35));
    const cap = this.solid(mixed(p.gem, p.exit, 0.4), 0.9);
    const blade = this.solid(mixed(p.exit, p.edge, 0.55));
    for (const cell of open) {
      if (busy.has(cell) || next() < 0.72) continue;
      const [x, z] = spot(cell);
      const group = new THREE.Group();
      // In a corner of the slab, so that nobody walks through it.
      group.position.set(x + (next() < 0.5 ? -0.33 : 0.33), 0, z + (next() < 0.5 ? -0.33 : 0.33));
      group.rotation.y = next() * 6;
      const kind = next();
      if (kind < 0.3)
        for (let i = 0; i < 3; i++)
          this.part(group, new THREE.DodecahedronGeometry(0.04 + next() * 0.05, 0), pebble, [
            next() * 0.2 - 0.1,
            0.03,
            next() * 0.2 - 0.1,
          ]);
      else if (kind < 0.42) {
        this.part(group, new THREE.SphereGeometry(0.08, 7, 6), bone, [0, 0.07, 0]);
        const rib = new THREE.CylinderGeometry(0.018, 0.018, 0.24, 5);
        this.part(group, rib, bone, [0.1, 0.02, 0.05]).rotation.z = Math.PI / 2;
      } else if (this.theme === 'cave')
        for (let i = 0; i < 2; i++) {
          const [mx, h] = [i * 0.13 - 0.06, 0.1 + next() * 0.12];
          this.part(group, new THREE.CylinderGeometry(0.018, 0.026, h, 5), bone, [mx, h / 2, 0]);
          const top = new THREE.SphereGeometry(0.07, 8, 5, 0, 6.3, 0, 1.6);
          this.part(group, top, cap, [mx, h - 0.01, 0]);
        }
      else if (this.theme === 'ruins')
        for (let i = 0; i < 5; i++)
          this.part(group, new THREE.ConeGeometry(0.025, 0.16 + next() * 0.16, 3), blade, [
            next() * 0.24 - 0.12,
            0.09,
            next() * 0.24 - 0.12,
          ]).rotation.z = next() * 0.6 - 0.3;
      still.add(group);
    }
  }

  private trap(
    trap: Dungeon['traps'][number],
    { stone, dark }: Record<'stone' | 'dark', THREE.Material>,
    still: THREE.Group,
  ) {
    const p = this.palette;
    const moving: THREE.Object3D[] = [];
    const warning = new THREE.MeshBasicMaterial({
      color: mixed(p.foe, p.you, 0.2),
      transparent: true,
      opacity: 0,
      depthWrite: false,
    });
    for (const cell of trap.over) {
      const [x, z] = spot(cell);
      const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.9), warning);
      plate.rotation.x = -Math.PI / 2;
      plate.position.set(x, 0.045, z);
      this.level.add(plate);
      const group = new THREE.Group();
      group.position.set(x, 0, z);
      if (trap.kind === 'spikes') {
        const metal = this.solid(mixed(p.light, p.dim, 0.3), 0.06);
        const base = new THREE.Group();
        base.position.set(x, 0, z);
        this.part(base, new THREE.BoxGeometry(0.84, 0.03, 0.84), stone, [0, 0.012, 0]);
        for (const i of [-0.25, 0, 0.25])
          for (const j of [-0.25, 0, 0.25]) {
            this.part(base, new THREE.CylinderGeometry(0.075, 0.075, 0.02, 8), dark, [i, 0.03, j]);
            this.part(group, new THREE.ConeGeometry(0.06, 0.5, 6), metal, [i, 0.25, j]);
          }
        still.add(base);
      } else {
        const flame = this.solid(mixed(p.foe, p.you, 0.5), 1.5);
        flame.transparent = true;
        flame.opacity = 0.85;
        for (const [i, j, h] of [
          [-0.2, 0.1, 0.6],
          [0.2, -0.1, 0.7],
          [0, 0.2, 0.5],
          [0, -0.05, 0.85],
        ])
          this.part(group, new THREE.ConeGeometry(0.17, h, 6), flame, [i, h / 2, j]).castShadow =
            false;
        this.glow(group, mixed(p.foe, p.you, 0.35), 2, 0.4);
        // Soot shows where it reaches while it is quiet.
        const soot = new THREE.Mesh(
          new THREE.CircleGeometry(0.42, 12),
          new THREE.MeshBasicMaterial({
            color: mixed(p.dark, p.dark, 0),
            transparent: true,
            opacity: 0.45,
          }),
        );
        soot.rotation.x = -Math.PI / 2;
        soot.position.set(x, 0.03, z);
        this.level.add(soot);
      }
      this.level.add(group);
      moving.push(group);
    }
    if (trap.kind === 'fire') {
      // The mouth in the wall, on the side it breathes from.
      const [vx, vz] = spot(trap.cell);
      const [fx, fz] = spot(trap.over[0]);
      const mouth = new THREE.Group();
      mouth.position.set(vx + (fx - vx) * 0.5, 0.36, vz + (fz - vz) * 0.5);
      mouth.rotation.y = Math.atan2(fx - vx, fz - vz);
      this.part(mouth, new THREE.BoxGeometry(0.56, 0.5, 0.14), stone, [0, 0, 0]);
      this.part(mouth, new THREE.BoxGeometry(0.34, 0.24, 0.08), dark, [0, -0.04, 0.05]);
      const ember = this.solid(mixed(p.foe, p.you, 0.2), 1);
      for (const x of [-0.13, 0.13])
        this.part(mouth, new THREE.SphereGeometry(0.04, 6, 5), ember, [x, 0.15, 0.08]);
      still.add(mouth);
    }
    this.traps.push({ moving, warning });
  }

  private barrel(cell: number) {
    const p = this.palette;
    const group = new THREE.Group();
    const wood = this.solid(mixed(p.foe, p.you, 0.4).lerp(mixed(p.dark, p.dark, 0), 0.3), 0.05);
    const hoop = this.solid(mixed(p.dim, p.edge, 0.4));
    this.part(group, new THREE.CylinderGeometry(0.27, 0.27, 0.62, 10), wood, [0, 0.33, 0]);
    for (const y of [0.14, 0.52])
      this.part(group, new THREE.CylinderGeometry(0.29, 0.29, 0.06, 10), hoop, [0, y, 0]);
    this.part(group, new THREE.CylinderGeometry(0.02, 0.02, 0.16, 5), hoop, [0, 0.7, 0]);
    const spark = this.glow(group, mixed(p.you, p.foe, 0.3), 1.1, 0.8);
    spark.name = 'fuse';
    const [x, z] = spot(cell);
    group.position.set(x, 0, z);
    this.barrels.set(cell, group);
    this.level.add(group);
  }

  private pass(
    mesh: THREE.Mesh<THREE.BufferGeometry, THREE.Material & { opacity: number }>,
    time: number,
    step: (done: number) => void,
  ) {
    this.level.add(mesh);
    this.passing.push({ object: mesh, material: mesh.material, left: time, time, step });
  }

  private figure(cell: number, body: THREE.MeshStandardMaterial): Figure {
    const group = new THREE.Group();
    const [x, z] = spot(cell);
    group.position.set(x, 0, z);
    this.level.add(group);
    return { group, body, dx: 0, dz: 0, lunge: 0, flash: 0 };
  }
  private eyes(to: THREE.Object3D, y: number, z: number, apart: number, size: number) {
    const white = this.solid(mixed(this.palette.light, this.palette.light, 0), 0.5);
    const dark = this.solid(mixed(this.palette.dark, this.palette.dark, 0));
    for (const x of [-apart, apart]) {
      this.part(to, new THREE.SphereGeometry(size, 8, 6), white, [x, y, z]);
      this.part(to, new THREE.SphereGeometry(size * 0.55, 6, 5), dark, [x, y, z + size * 0.7]);
    }
  }
  private person(cell: number): Figure {
    const p = this.palette;
    const cloak = this.solid(mixed(p.you, p.dark, 0.05), 0.18);
    const f = this.figure(cell, cloak);
    const skin = this.solid(mixed(p.light, p.you, 0.3), 0.1);
    this.part(f.group, new THREE.ConeGeometry(0.34, 0.75, 8), cloak, [0, 0.38, 0]);
    this.part(f.group, new THREE.SphereGeometry(0.2, 10, 8), skin, [0, 0.82, 0]);
    this.part(f.group, new THREE.ConeGeometry(0.24, 0.36, 8), cloak, [0, 1.05, -0.03]);
    this.eyes(f.group, 0.84, 0.17, 0.075, 0.035);
    const lantern = this.solid(mixed(p.you, p.light, 0.5), 1);
    this.part(f.group, new THREE.BoxGeometry(0.13, 0.17, 0.13), lantern, [-0.36, 0.45, 0.12]);
    const steel = this.solid(mixed(p.light, p.light, 0), 0.25);
    const sword = new THREE.Group();
    this.part(sword, new THREE.BoxGeometry(0.05, 0.6, 0.1), steel, [0, 0.4, 0]);
    this.part(sword, new THREE.BoxGeometry(0.08, 0.05, 0.26), lantern, [0, 0.1, 0]);
    sword.position.set(0.36, 0.36, 0.16);
    sword.rotation.x = 0.5;
    const shield = this.part(
      f.group,
      new THREE.CylinderGeometry(0.22, 0.22, 0.05, 8),
      steel,
      [-0.2, 0.42, 0.32],
    );
    shield.rotation.x = Math.PI / 2;
    f.group.add(sword);
    this.gear = { sword, shield };
    return f;
  }
  private monster(kind: Kind, cell: number): Figure {
    const p = this.palette;
    const shade = { slime: 0.12, bat: 0, archer: 0.2, ogre: 0.3 }[kind];
    const body = this.solid(mixed(p.foe, p.dark, shade), 0.16);
    const f = this.figure(cell, body);
    if (kind === 'slime') {
      const blob = new THREE.SphereGeometry(0.36, 10, 7, 0, Math.PI * 2, 0, Math.PI * 0.55);
      this.part(f.group, blob, body, [0, 0.06, 0]);
      this.eyes(f.group, 0.26, 0.29, 0.12, 0.06);
    } else if (kind === 'bat') {
      this.part(f.group, new THREE.IcosahedronGeometry(0.19, 0), body, [0, 0.75, 0]);
      for (const side of [-1, 1]) {
        const wing = new THREE.BufferGeometry();
        wing.setAttribute(
          'position',
          new THREE.Float32BufferAttribute(
            [
              0,
              0,
              0.1,
              side * 0.5,
              0.12,
              0,
              side * 0.3,
              -0.04,
              -0.2,
              0,
              0,
              0.1,
              side * 0.3,
              -0.04,
              -0.2,
              0,
              0,
              -0.14,
            ],
            3,
          ),
        );
        wing.computeVertexNormals();
        body.side = THREE.DoubleSide;
        this.part(f.group, wing, body, [side * 0.1, 0.78, 0]).name = side < 0 ? 'left' : 'right';
      }
      this.eyes(f.group, 0.78, 0.16, 0.07, 0.04);
    } else if (kind === 'archer') {
      const bone = this.solid(mixed(p.light, p.foe, 0.15), 0.1);
      this.part(f.group, new THREE.ConeGeometry(0.27, 0.72, 7), body, [0, 0.36, 0]);
      this.part(f.group, new THREE.SphereGeometry(0.18, 9, 7), bone, [0, 0.78, 0]);
      this.part(f.group, new THREE.ConeGeometry(0.23, 0.3, 7), body, [0, 0.95, -0.05]);
      this.eyes(f.group, 0.79, 0.15, 0.07, 0.035);
      const bow = new THREE.TorusGeometry(0.28, 0.025, 5, 12, Math.PI);
      this.part(f.group, bow, bone, [0.1, 0.48, 0.24]).rotation.set(0, -Math.PI / 2, -Math.PI / 2);
    } else {
      this.part(f.group, new THREE.BoxGeometry(0.72, 0.7, 0.5), body, [0, 0.5, 0]);
      this.part(f.group, new THREE.BoxGeometry(0.46, 0.4, 0.42), body, [0, 1.02, 0.06]);
      for (const x of [-0.44, 0.44])
        this.part(f.group, new THREE.BoxGeometry(0.2, 0.6, 0.24), body, [x, 0.46, 0.06]);
      const tusk = this.solid(mixed(p.light, p.light, 0));
      for (const x of [-0.13, 0.13])
        this.part(f.group, new THREE.ConeGeometry(0.05, 0.16, 5), tusk, [x, 0.93, 0.29]);
      this.eyes(f.group, 1.08, 0.27, 0.11, 0.05);
    }
    return f;
  }

  /** Reacts to what the last turn did. */
  show(events: readonly Event[], move: number) {
    const lunge = (f: Figure | undefined, x: number, z: number) => {
      if (f) [f.dx, f.dz, f.lunge] = [Math.sign(x), Math.sign(z), 1];
    };
    const step = STEPS[move as 0 | 1 | 2 | 3] ?? 0;
    for (const e of events) {
      if (e.what === 'hit' || e.what === 'kill') {
        const f = this.figures.get(e.id);
        if (!e.by) lunge(this.hero, Math.abs(step) === 1 ? step : 0, Math.abs(step) > 1 ? step : 0);
        if (f) f.flash = 1;
        if (f) this.burst(f.group.position, this.palette.foe, e.what === 'kill' ? 14 : 5);
        if (f && e.what === 'kill') {
          f.group.visible = false;
          this.figures.delete(e.id);
        }
      } else if (e.what === 'bite') {
        const f = this.figures.get(e.id);
        const h = this.hero.group.position;
        if (f) {
          const [x, z] = [h.x - f.group.position.x, h.z - f.group.position.z];
          lunge(f, Math.abs(x) > 0.5 ? x : 0, Math.abs(z) > 0.5 ? z : 0);
        }
        this.hero.flash = 1;
        this.shake = 0.12 * e.hearts;
      } else if (e.what === 'hurt') {
        this.hero.flash = 1;
        this.shake = 0.12 * e.hearts;
        this.burst(this.hero.group.position, this.palette.foe, 7);
      } else if (e.what === 'block') this.burst(this.hero.group.position, this.palette.light, 9);
      else if (e.what === 'light')
        lunge(
          this.hero,
          Math.abs(step) === 1 && this.beside(e.cell, step) ? step : 0,
          Math.abs(step) > 1 && this.beside(e.cell, step) ? step : 0,
        );
      else if (e.what === 'blast') this.blast(e.cell);
      else if (e.what === 'shot') this.arrow(e.from, e.to);
      else if (e.what === 'sword' || e.what === 'shield')
        this.burst(this.hero.group.position, this.palette.you, 16);
      else if (e.what === 'gem' || e.what === 'potion')
        this.burst(this.hero.group.position, this.palette[e.what], 10);
      else if (e.what === 'exit') this.burst(this.hero.group.position, this.palette.exit, 26);
      else if (e.what === 'wall')
        lunge(this.hero, Math.abs(step) === 1 ? step : 0, Math.abs(step) > 1 ? step : 0);
    }
  }
  private beside(cell: number, step: number) {
    const [x, z] = spot(cell - step);
    const { position } = this.hero.group;
    return Math.hypot(x - position.x, z - position.z) < 0.9;
  }
  private blast(cell: number) {
    const p = this.palette;
    const [x, z] = spot(cell);
    const at = new THREE.Vector3(x, 0.4, z);
    const ball = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.4, 1),
      new THREE.MeshBasicMaterial({
        color: mixed(p.you, p.foe, 0.5),
        transparent: true,
        depthWrite: false,
      }),
    );
    ball.position.copy(at);
    this.pass(ball, 0.45, (done) => ball.scale.setScalar(0.2 + 0.95 * Math.sqrt(done)));
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.82, 1, 28),
      new THREE.MeshBasicMaterial({
        color: mixed(p.light, p.you, 0.4),
        transparent: true,
        depthWrite: false,
      }),
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(x, 0.08, z);
    this.pass(ring, 0.6, (done) => ring.scale.setScalar(0.3 + 2 * done));
    this.burst(at, p.you, 18);
    this.shake = 0.32;
  }
  private arrow(from: number, to: number) {
    const [[ax, az], [bx, bz]] = [spot(from), spot(to)];
    const arrow = new THREE.Mesh(
      new THREE.BoxGeometry(0.05, 0.05, 0.55),
      new THREE.MeshBasicMaterial({
        color: mixed(this.palette.light, this.palette.light, 0),
        transparent: true,
      }),
    );
    arrow.rotation.y = Math.atan2(bx - ax, bz - az);
    this.pass(arrow, 0.16, (done) =>
      arrow.position.set(ax + (bx - ax) * done, 0.5, az + (bz - az) * done),
    );
  }
  private burst(from: THREE.Vector3, color: string, count: number) {
    const next = createRng(this.sparks.length + count);
    for (let i = 0; i < count; i++) {
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(0.09, 0.09, 0.09),
        this.solid(mixed(color, this.palette.light, 0.15), 0.8),
      );
      mesh.position.copy(from).add(new THREE.Vector3(0, 0.5, 0));
      const a = next() * 6.3;
      this.sparks.push({
        mesh,
        v: new THREE.Vector3(Math.cos(a) * 2, 2 + next() * 2.5, Math.sin(a) * 2),
        left: 0.6,
      });
      this.level.add(mesh);
    }
  }

  resize(width: number, height: number, ratio: number) {
    this.renderer.setPixelRatio(Math.min(2, ratio));
    this.renderer.setSize(Math.max(1, width), Math.max(1, height), false);
    this.camera.aspect = width / height;
    this.narrow = this.camera.aspect < 1.2;
    this.camera.updateProjectionMatrix();
  }

  draw(game: Game, t: number, dt: number, cut = false) {
    if (!this.dungeon) return;
    const soft = cut ? 1 : 1 - Math.exp(-dt * 16);
    const slide = (f: Figure, cell: number, bob: number) => {
      const [x, z] = spot(cell);
      const { position, rotation } = f.group;
      const [gx, gz] = [x - position.x, z - position.z];
      if (Math.hypot(gx, gz) > 0.08) rotation.y = Math.atan2(gx, gz);
      position.x += gx * soft;
      position.z += gz * soft;
      position.y = bob + Math.min(0.22, Math.hypot(gx, gz) * 0.35);
      f.lunge = Math.max(0, f.lunge - dt * 6);
      f.flash = Math.max(0, f.flash - dt * 4);
      if (f.lunge) rotation.y = Math.atan2(f.dx, f.dz);
      const reach = Math.sin(f.lunge * Math.PI) * 0.4;
      f.group.children.forEach((part) => {
        part.userData.z ??= part.position.z;
        part.position.z = (part.userData.z as number) + reach;
      });
      f.body.emissiveIntensity = 0.17 + f.flash * 1.3;
    };
    slide(this.hero, game.you, 0);
    this.hero.group.scale.setScalar(game.over === 'dead' ? 0.6 : 1);
    this.hero.group.rotation.z = game.over === 'dead' ? 1.3 : 0;
    for (const m of game.monsters) {
      const f = this.figures.get(m.id);
      if (!f) continue;
      slide(f, m.cell, m.kind === 'bat' ? 0.08 * Math.sin(t * 5 + m.id) : 0);
      if (m.kind === 'slime') f.group.scale.set(1, 1 + 0.12 * Math.sin(t * 4 + m.id * 2), 1);
      if (m.kind === 'bat')
        for (const part of f.group.children) {
          if (part.name === 'left') part.rotation.z = 0.6 * Math.sin(t * 16 + m.id);
          if (part.name === 'right') part.rotation.z = -0.6 * Math.sin(t * 16 + m.id);
        }
    }
    for (const [cell, group] of this.things) {
      group.visible = game.things.has(cell);
      if (group.name === 'chest') continue;
      group.rotation.y = t * 1.6 + cell;
      group.position.y = 0.05 * Math.sin(t * 2.4 + cell);
    }
    if (this.gear) {
      this.gear.sword.visible = game.sword;
      this.gear.shield.visible = game.shield > 0;
    }
    game.dungeon.traps.forEach((trap, i) => {
      const { moving, warning } = this.traps[i];
      const state = game.over ? 0 : stateOf(trap, game.turn);
      const quick = cut ? 1 : 1 - Math.exp(-dt * 18);
      const goal = state === 1 ? 0.26 + 0.14 * Math.sin(t * 9) : 0;
      warning.opacity += (goal - warning.opacity) * quick;
      moving.forEach((group, k) => {
        if (trap.kind === 'spikes') {
          const y = state === 2 ? 0 : state === 1 ? -0.38 : -0.62;
          group.position.y += (y - group.position.y) * quick;
          group.visible = group.position.y > -0.55;
        } else {
          const size = state === 2 ? 1 + 0.12 * Math.sin(t * 21 + k * 2) : 0.001;
          group.scale.y += (size - group.scale.y) * quick;
          group.scale.x = group.scale.z = Math.min(1, group.scale.y + 0.01);
          group.visible = group.scale.y > 0.03;
        }
      });
    });
    for (const [cell, group] of this.barrels) {
      const fuse = game.barrels.get(cell);
      group.visible = fuse !== undefined;
      const lit = typeof fuse === 'number';
      group.getObjectByName('fuse')!.visible = lit;
      group.scale.setScalar(lit ? 1 + 0.07 * Math.sin(t * (fuse === 1 ? 34 : 18)) : 1);
    }
    // A drawn bow: the cells the arrow will cross.
    const aiming = new Set<number>();
    for (const m of game.monsters) {
      if (!m.aim || game.over) continue;
      aiming.add(m.id);
      const line = game.lineOf(m.cell, m.aim);
      if (!line.length) continue;
      let beam = this.aims.get(m.id);
      if (!beam) {
        beam = new THREE.Mesh(
          new THREE.PlaneGeometry(1, 1),
          new THREE.MeshBasicMaterial({
            color: mixed(this.palette.foe, this.palette.light, 0.1),
            transparent: true,
            depthWrite: false,
          }),
        );
        beam.rotation.order = 'YXZ';
        this.aims.set(m.id, beam);
        this.level.add(beam);
      }
      const [ax, az] = spot(m.cell);
      const [bx, bz] = spot(line.at(-1)!);
      const turn = Math.atan2(bx - ax, bz - az);
      beam.visible = true;
      beam.scale.set(0.16, Math.hypot(bx - ax, bz - az), 1);
      beam.position.set((ax + bx) / 2, 0.07, (az + bz) / 2);
      beam.rotation.set(-Math.PI / 2, turn, 0);
      (beam.material as THREE.MeshBasicMaterial).opacity = 0.55 + 0.25 * Math.sin(t * 12);
      const archer = this.figures.get(m.id);
      if (archer) archer.group.rotation.y = turn;
    }
    for (const [id, beam] of this.aims) if (!aiming.has(id)) beam.visible = false;
    for (const x of this.passing) {
      x.left -= dt;
      const done = Math.min(1, 1 - x.left / x.time);
      x.step(done);
      x.material.opacity = 0.9 * (1 - done * done);
    }
    this.passing = this.passing.filter((x) => {
      if (x.left > 0) return true;
      this.level.remove(x.object);
      if (x.object instanceof THREE.Mesh) x.object.geometry.dispose();
      x.material.dispose();
      return false;
    });
    for (const s of this.sparks) {
      s.left -= dt;
      s.v.y -= 11 * dt;
      s.mesh.position.addScaledVector(s.v, dt);
      s.mesh.visible = s.left > 0;
    }
    if (this.sparks.length && this.sparks.every((s) => s.left <= 0)) {
      for (const s of this.sparks) {
        this.level.remove(s.mesh);
        s.mesh.geometry.dispose();
        (s.mesh.material as THREE.Material).dispose();
      }
      this.sparks = [];
    }

    const p = this.palette;
    const at = this.hero.group.position;
    this.lamp.color.copy(mixed(p.you, p.light, 0.5));
    this.lamp.position.set(at.x + 0.2, 1.7, at.z + 0.4);
    this.lamp.intensity = 13 + 0.9 * Math.sin(t * 9) * Math.sin(t * 5.3);
    this.lamp.distance = 9;
    this.gate.color.setStyle(p.exit);
    this.gate.intensity = 7 + Math.sin(t * 2);
    this.gate.distance = 5;
    this.hemi.color.setStyle(p.light);
    this.hemi.groundColor.setStyle(p.edge);
    this.hemi.intensity = 0.8;
    const nearest = [...this.torches]
      .sort((a, b) => a.at.distanceToSquared(at) - b.at.distanceToSquared(at))
      .slice(0, this.torchLights.length);
    this.torchLights.forEach((light, i) => {
      const torch = nearest[i];
      light.intensity = torch ? 5 + Math.sin(t * 11 + torch.at.x * 3) * Math.sin(t * 7.3) : 0;
      if (torch) light.position.copy(torch.at);
      light.distance = 5.5;
      light.color.copy(mixed(p.you, p.foe, 0.3));
    });
    for (const [i, { flame }] of this.torches.entries())
      flame.scale.set(1, 1 + 0.25 * Math.sin(t * 13 + i * 2), 1);
    this.motes.material.color.copy(mixed(p.you, p.light, 0.5));
    this.motes.position.set(
      0.4 * Math.sin(t * 0.21),
      0.2 * Math.sin(t * 0.33),
      0.4 * Math.cos(t * 0.17),
    );
    this.moon.color.setStyle(p.light);
    this.moon.intensity = 0.8;

    const follow = cut ? 1 : 1 - Math.exp(-dt * 5);
    // Near the edge of the map you walk off center, so that the dark outside does not fill the view.
    const [wide, deep] = this.narrow ? [3, 5] : [6, 5];
    const inside = (v: number, room: number, size: number) =>
      Math.min(size - 1 - room, Math.max(room, v));
    this.look.lerp(
      new THREE.Vector3(inside(at.x, wide, COLS), 0, inside(at.z, deep, ROWS)),
      follow,
    );
    this.shake = Math.max(0, this.shake - dt * 0.7);
    const jolt = this.shake * Math.sin(t * 70);
    const far = this.narrow ? 1.3 : 1.12;
    this.camera.position.set(this.look.x + jolt, 11.5 * far, this.look.z + 5.6 * far);
    this.camera.lookAt(this.look.x + jolt, 0, this.look.z + 0.2);
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.clear();
    this.halo.dispose();
    this.motes.geometry.dispose();
    this.motes.material.dispose();
    this.moon.shadow.map?.dispose();
    this.renderer.dispose();
  }
}

export function hasWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'));
  } catch {
    return false;
  }
}
