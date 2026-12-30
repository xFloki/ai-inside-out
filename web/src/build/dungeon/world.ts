/**
 * The dungeon in Three.js, seen from above and behind. `load` builds the walls of a dungeon and
 * `draw` renders one frame: every figure slides to the cell where the game says it is. This file is
 * the only one here that imports three, and the page loads it with a dynamic import.
 */
import * as THREE from 'three';
import { createRng } from '../../lib/core/rng.ts';
import { spot, type Dungeon, type Event, type Game, type Kind } from './game';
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
}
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

const mixed = (a: string, b: string, t: number) =>
  new THREE.Color().setStyle(a).lerp(new THREE.Color().setStyle(b), t);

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
  }

  setPalette(palette: Palette) {
    this.palette = palette;
    if (this.dungeon) this.load(this.dungeon);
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
      if (!(o instanceof THREE.Mesh)) return;
      o.geometry.dispose();
      for (const m of [o.material].flat()) (m as THREE.Material).dispose();
      if (o instanceof THREE.InstancedMesh) o.dispose();
    });
    this.level.clear();
    this.figures.clear();
    this.things.clear();
    this.sparks = [];
  }

  load(dungeon: Dungeon) {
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
    const stone = mixed(p.dim, p.light, 0.1);
    blocks(open, [0.95, 0.2, 0.95], mixed(p.edge, p.dim, 0.5), stone, () => -0.1 - next() * 0.03);
    blocks(
      walls,
      [1, 0.8, 1],
      mixed(p.edge, p.dim, 0.25),
      mixed(p.dim, p.edge, 0.3),
      () => 0.18 + next() * 0.08,
    );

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
    arch.position.set(ex, 0, ez);
    this.level.add(arch);
    this.gate.position.set(ex, 1, ez + 0.4);

    for (const [cell, thing] of dungeon.things) {
      const group = new THREE.Group();
      const color = thing === 'gem' ? p.gem : p.potion;
      const material = this.solid(mixed(color, p.light, 0.1), 0.6);
      if (thing === 'gem')
        this.part(group, new THREE.OctahedronGeometry(0.22), material, [0, 0.4, 0]).scale.y = 1.3;
      else {
        this.part(group, new THREE.SphereGeometry(0.2, 10, 8), material, [0, 0.26, 0]);
        this.part(
          group,
          new THREE.CylinderGeometry(0.07, 0.09, 0.2, 8),
          this.solid(stone),
          [0, 0.5, 0],
        );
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
    this.part(f.group, new THREE.BoxGeometry(0.13, 0.17, 0.13), lantern, [0.36, 0.45, 0.12]);
    return f;
  }
  private monster(kind: Kind, cell: number): Figure {
    const p = this.palette;
    const shade = { slime: 0.12, bat: 0, ogre: 0.3 }[kind];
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
        lunge(this.hero, Math.abs(step) === 1 ? step : 0, Math.abs(step) > 1 ? step : 0);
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
      } else if (e.what === 'gem' || e.what === 'potion')
        this.burst(this.hero.group.position, this.palette[e.what], 10);
      else if (e.what === 'exit') this.burst(this.hero.group.position, this.palette.exit, 26);
      else if (e.what === 'wall')
        lunge(this.hero, Math.abs(step) === 1 ? step : 0, Math.abs(step) > 1 ? step : 0);
    }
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
      group.rotation.y = t * 1.6 + cell;
      group.position.y = 0.05 * Math.sin(t * 2.4 + cell);
    }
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
    this.hemi.intensity = 0.85;
    this.moon.color.setStyle(p.light);
    this.moon.intensity = 1.1;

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
