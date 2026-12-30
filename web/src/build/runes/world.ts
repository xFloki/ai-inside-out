/**
 * The corridor in Three.js: stone, torches, and whoever is in the way.
 *
 * `Corridor.draw(view)` renders one frame of a Quest. This file is the only one here that imports
 * three, and the stage loads it with a dynamic import.
 */
import * as THREE from 'three';
import { random } from '../ghost/learner';
import { LASTS, type Quest } from './quest';
import type { Drawing, Rune } from './rune';

export interface Palette {
  dark: string;
  edge: string;
  light: string;
  dim: string;
  /** One color for each spell: fire, water, bolt, open. */
  spells: readonly string[];
}
export interface View {
  quest: Quest;
  /** The line you drew, which flies as a spell. */
  drawing: Drawing | null;
  t: number;
  dt: number;
  calm: boolean;
}

const WIDE = 2.5;
const HIGH = 3.7;
const PART = 3.2;
const PARTS = 9;
const SPARKS = 90;
const EYE = 1.55;

const mixed = (a: string, b: string, t: number) =>
  new THREE.Color().setStyle(a).lerp(new THREE.Color().setStyle(b), t);
const ease = (t: number) => 1 - (1 - t) ** 3;
const within = (t: number) => Math.min(1, Math.max(0, t));

interface Foe {
  group: THREE.Group;
  /** Parts by name, which move on their own. */
  part: Record<string, THREE.Object3D>;
}

export class Corridor {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(56, 1, 0.1, 60);
  private materials: Record<string, THREE.MeshStandardMaterial | THREE.MeshBasicMaterial> = {};
  private walls = new THREE.Group();
  private flames: THREE.Mesh[] = [];
  private torches: THREE.PointLight[] = [];
  private foes: Foe[] = [];
  private hemi = new THREE.HemisphereLight();
  private lamp = new THREE.PointLight();
  private flash = new THREE.PointLight();
  private spell = new THREE.Group();
  private flying: Drawing | null = null;
  private sparks: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private drift: Float32Array;
  private burst = 0;
  private walked = 0;
  private goal = 0;
  private before: Quest['phase'] = 'come';
  private palette: Palette;

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.palette = palette;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.3;
    this.scene.fog = new THREE.Fog(0, 6, 23);
    this.buildWalls();
    this.foes = [this.snowman(), this.candle(), this.armor(), this.door()];
    for (const { group } of this.foes) this.scene.add(group);

    const spots = new THREE.BufferGeometry();
    spots.setAttribute(
      'position',
      new THREE.Float32BufferAttribute(new Float32Array(SPARKS * 3), 3),
    );
    this.sparks = new THREE.Points(
      spots,
      new THREE.PointsMaterial({ size: 0.09, transparent: true, depthWrite: false }),
    );
    this.sparks.frustumCulled = false;
    const next = random(4);
    this.drift = Float32Array.from({ length: SPARKS * 3 }, () => next() * 2 - 1);
    this.lamp.position.set(0, 1.9, 0.4);
    this.lamp.intensity = 8;
    this.lamp.distance = 13;
    this.lamp.decay = 1.3;
    this.flash.distance = 9;
    this.hemi.intensity = 0.6;
    this.scene.add(this.sparks, this.lamp, this.flash, this.hemi, this.spell);
    this.setPalette(palette);
  }

  private solid(name: string, rough = 0.92): THREE.MeshStandardMaterial {
    this.materials[name] ??= new THREE.MeshStandardMaterial({
      roughness: rough,
      flatShading: true,
    });
    return this.materials[name] as THREE.MeshStandardMaterial;
  }
  private glow(name: string): THREE.MeshBasicMaterial {
    this.materials[name] ??= new THREE.MeshBasicMaterial();
    return this.materials[name] as THREE.MeshBasicMaterial;
  }

  private buildWalls() {
    const next = random(21);
    const stones: Record<string, THREE.Matrix4[]> = {
      stoneA: [],
      stoneB: [],
      floorA: [],
      floorB: [],
    };
    const put = (name: string, x: number, y: number, z: number, w: number, h: number, d: number) =>
      stones[name].push(
        new THREE.Matrix4().compose(
          new THREE.Vector3(x, y, z),
          new THREE.Quaternion(),
          new THREE.Vector3(w, h, d),
        ),
      );
    for (let p = 0; p < PARTS; p++) {
      const z = -p * PART;
      for (const side of [-1, 1]) {
        // Rows of blocks, each a little further in or out than its neighbors.
        for (let row = 0; row < 5; row++)
          for (let i = 0; i < 2; i++) {
            const long = PART / 2;
            const shift = row % 2 ? long / 2 : 0;
            put(
              next() < 0.4 ? 'stoneA' : 'stoneB',
              side * (WIDE + 0.25 - next() * 0.09),
              0.37 + row * 0.74,
              z - long * (i + 0.5) - shift,
              0.5,
              0.7,
              long - 0.05,
            );
          }
        put('stoneA', side * (WIDE - 0.12), HIGH / 2, z, 0.45, HIGH, 0.5);
        const torch = new THREE.Group();
        const bowl = new THREE.Mesh(
          new THREE.CylinderGeometry(0.13, 0.06, 0.26, 6),
          this.solid('iron'),
        );
        const flame = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.36, 6), this.glow('flame'));
        flame.position.y = 0.28;
        torch.position.set(side * (WIDE - 0.45), 2.1, z);
        torch.add(bowl, flame);
        torch.visible = (p + (side > 0 ? 1 : 0)) % 2 === 0;
        if (torch.visible) this.flames.push(flame);
        this.walls.add(torch);
      }
      for (let x = 0; x < 4; x++)
        for (let i = 0; i < 2; i++)
          put(
            next() < 0.5 ? 'floorA' : 'floorB',
            -WIDE + (WIDE / 2) * (x + 0.5),
            -0.1 + next() * 0.025,
            z - (PART / 2) * (i + 0.5),
            WIDE / 2 - 0.04,
            0.2,
            PART / 2 - 0.04,
          );
      // The arch over each pair of pillars, and the ceiling behind it.
      put('stoneA', 0, HIGH - 0.02, z, 2 * WIDE, 0.42, 0.5);
      put('stoneB', 0, HIGH + 0.25, z - PART / 2, 2 * WIDE + 0.6, 0.3, PART);
    }
    const block = new THREE.BoxGeometry(1, 1, 1);
    for (const [name, at] of Object.entries(stones)) {
      const mesh = new THREE.InstancedMesh(block, this.solid(name), at.length);
      at.forEach((m, i) => mesh.setMatrixAt(i, m));
      mesh.frustumCulled = false;
      this.walls.add(mesh);
    }
    this.scene.add(this.walls);
    for (let i = 0; i < 4; i++) {
      const light = new THREE.PointLight();
      light.distance = 8;
      light.decay = 1.4;
      this.torches.push(light);
      this.scene.add(light);
    }
  }

  // ── Who is in the way ──
  private kit() {
    const group = new THREE.Group();
    const part: Foe['part'] = {};
    const add = (
      name: string,
      geometry: THREE.BufferGeometry,
      material: THREE.Material,
      [x, y, z]: [number, number, number],
      to: THREE.Object3D = group,
    ) => {
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(x, y, z);
      mesh.userData.home = mesh.position.clone();
      to.add(mesh);
      if (name) part[name] = mesh;
      return mesh;
    };
    /** Two eyes with a glint, looking at you. */
    const eyes = (to: THREE.Object3D, y: number, z: number, apart: number, size: number) => {
      for (const side of [-1, 1]) {
        const eye = add(
          '',
          new THREE.SphereGeometry(size, 10, 8),
          this.solid('ink', 0.3),
          [side * apart, y, z],
          to,
        );
        add(
          '',
          new THREE.SphereGeometry(size * 0.32, 6, 5),
          this.glow('white'),
          [-size * 0.3, size * 0.35, size * 0.8],
          eye,
        );
      }
    };
    return { group, part, add, eyes };
  }
  private snowman(): Foe {
    const { group, part, add, eyes } = this.kit();
    const snow = this.solid('snow');
    add('low', new THREE.IcosahedronGeometry(0.72, 2), snow, [0, 0.62, 0]);
    const middle = add('middle', new THREE.IcosahedronGeometry(0.52, 2), snow, [0, 1.5, 0]);
    const head = add('head', new THREE.IcosahedronGeometry(0.38, 2), snow, [0, 2.18, 0]);
    eyes(head, 0.08, 0.32, 0.13, 0.05);
    const nose = add(
      'nose',
      new THREE.ConeGeometry(0.06, 0.42, 7),
      this.solid('carrot'),
      [0, -0.03, 0.52],
      head,
    );
    nose.rotation.x = Math.PI / 2;
    for (let i = 0; i < 5; i++) {
      const a = -0.7 + i * 0.35;
      add(
        '',
        new THREE.SphereGeometry(0.025, 5, 4),
        this.solid('ink'),
        [0.17 * Math.sin(a), -0.13 - 0.05 * Math.cos(a), 0.34],
        head,
      );
    }
    const hat = add(
      'hat',
      new THREE.CylinderGeometry(0.42, 0.42, 0.05, 14),
      this.solid('felt'),
      [0, 2.48, 0],
    );
    add('', new THREE.CylinderGeometry(0.25, 0.27, 0.36, 14), this.solid('felt'), [0, 0.2, 0], hat);
    add(
      '',
      new THREE.CylinderGeometry(0.275, 0.275, 0.09, 14),
      this.solid('carrot'),
      [0, 0.08, 0],
      hat,
    );
    for (const side of [-1, 1]) {
      const arm = add(
        side < 0 ? 'left' : 'right',
        new THREE.CylinderGeometry(0.03, 0.045, 0.95, 5),
        this.solid('wood'),
        [side * 0.82, 1.68, 0.05],
      );
      arm.rotation.z = side * -1.1;
    }
    for (const y of [-0.14, 0.12])
      add('', new THREE.SphereGeometry(0.05, 6, 5), this.solid('ink'), [0, y, 0.5], middle);
    return { group, part };
  }
  private candle(): Foe {
    const { group, part, add, eyes } = this.kit();
    const wax = this.solid('wax');
    add('dish', new THREE.CylinderGeometry(0.85, 0.7, 0.16, 16), this.solid('iron'), [0, 0.1, 0]);
    const body = add('body', new THREE.CylinderGeometry(0.46, 0.52, 1.6, 14), wax, [0, 0.96, 0]);
    for (const [a, long] of [
      [0.5, 0.5],
      [2.2, 0.34],
      [3.6, 0.6],
      [5.1, 0.42],
    ])
      add(
        '',
        new THREE.CapsuleGeometry(0.09, long, 3, 7),
        wax,
        [0.44 * Math.cos(a), 0.72 - long / 2, 0.44 * Math.sin(a)],
        body,
      );
    eyes(body, 0.32, 0.45, 0.17, 0.07);
    // A smug little mouth.
    const mouth = add(
      '',
      new THREE.TorusGeometry(0.12, 0.022, 5, 10, Math.PI * 0.75),
      this.solid('ink'),
      [0.03, 0.14, 0.475],
      body,
    );
    mouth.rotation.z = Math.PI * 1.2;
    add('wick', new THREE.CylinderGeometry(0.025, 0.025, 0.2, 5), this.solid('ink'), [0, 1.85, 0]);
    const flame = add(
      'flame',
      new THREE.SphereGeometry(0.17, 10, 10),
      this.glow('flame'),
      [0, 2.12, 0],
    );
    flame.scale.set(1, 1.8, 1);
    return { group, part };
  }
  private armor(): Foe {
    const { group, part, add } = this.kit();
    const steel = this.solid('steel', 0.38);
    steel.metalness = 0.55;
    const dark = this.solid('ink');
    for (const side of [-1, 1]) {
      add(side < 0 ? 'legL' : 'legR', new THREE.CylinderGeometry(0.17, 0.14, 0.85, 8), steel, [
        side * 0.24,
        0.45,
        0,
      ]);
      add(side < 0 ? 'footL' : 'footR', new THREE.BoxGeometry(0.26, 0.14, 0.46), steel, [
        side * 0.24,
        0.07,
        0.08,
      ]);
      add(side < 0 ? 'armL' : 'armR', new THREE.CylinderGeometry(0.13, 0.1, 0.85, 8), steel, [
        side * 0.66,
        1.3,
        0.04,
      ]);
      add(side < 0 ? 'padL' : 'padR', new THREE.SphereGeometry(0.25, 10, 7), steel, [
        side * 0.6,
        1.74,
        0,
      ]);
    }
    const chest = add(
      'chest',
      new THREE.CylinderGeometry(0.52, 0.36, 0.95, 9),
      steel,
      [0, 1.36, 0],
    );
    add('', new THREE.BoxGeometry(0.08, 0.7, 0.06), this.solid('trim'), [0, 0, 0.45], chest);
    add('', new THREE.BoxGeometry(0.46, 0.08, 0.06), this.solid('trim'), [0, 0.14, 0.45], chest);
    const head = add('head', new THREE.CylinderGeometry(0.27, 0.31, 0.52, 9), steel, [0, 2.16, 0]);
    add(
      '',
      new THREE.SphereGeometry(0.27, 9, 6, 0, Math.PI * 2, 0, Math.PI / 2),
      steel,
      [0, 0.26, 0],
      head,
    );
    add('', new THREE.BoxGeometry(0.42, 0.09, 0.12), dark, [0, 0.05, 0.24], head);
    for (const side of [-1, 1])
      add(
        '',
        new THREE.SphereGeometry(0.03, 6, 5),
        this.glow('white'),
        [side * 0.09, 0.05, 0.31],
        head,
      );
    const plume = add(
      'plume',
      new THREE.ConeGeometry(0.11, 0.55, 6),
      this.solid('felt'),
      [0, 0.68, -0.06],
      head,
    );
    plume.rotation.x = -0.35;
    return { group, part };
  }
  private door(): Foe {
    const { group, part, add, eyes } = this.kit();
    const wood = this.solid('wood');
    const frame = this.solid('stoneA');
    for (const side of [-1, 1])
      add('', new THREE.BoxGeometry(0.35, 2.9, 0.5), frame, [side * 1.12, 1.45, 0]);
    add('', new THREE.BoxGeometry(2.6, 0.4, 0.5), frame, [0, 3.05, 0]);
    // The hinge is on the left: the leaf hangs from a point there.
    const hinge = new THREE.Group();
    hinge.position.set(-0.94, 0, 0);
    group.add(hinge);
    part.hinge = hinge;
    for (let i = 0; i < 4; i++)
      add('', new THREE.BoxGeometry(0.45, 2.8, 0.2), wood, [0.235 + i * 0.47, 1.42, 0], hinge);
    for (const y of [0.55, 2.35])
      add('', new THREE.BoxGeometry(1.8, 0.13, 0.26), this.solid('iron'), [0.94, y, 0], hinge);
    const face = new THREE.Group();
    face.position.set(0.94, 1.72, 0.1);
    hinge.add(face);
    eyes(face, 0.12, 0.04, 0.3, 0.09);
    const brow = add(
      '',
      new THREE.BoxGeometry(0.9, 0.07, 0.08),
      this.solid('ink'),
      [0, 0.3, 0.05],
      face,
    );
    brow.rotation.z = 0.06;
    // The lock is its mouth.
    add(
      '',
      new THREE.CylinderGeometry(0.17, 0.17, 0.07, 14),
      this.solid('trim'),
      [0, -0.3, 0.05],
      face,
    ).rotation.x = Math.PI / 2;
    add(
      '',
      new THREE.CylinderGeometry(0.05, 0.05, 0.09, 8),
      this.solid('ink'),
      [0, -0.27, 0.06],
      face,
    ).rotation.x = Math.PI / 2;
    add('', new THREE.BoxGeometry(0.05, 0.12, 0.09), this.solid('ink'), [0, -0.35, 0.06], face);
    return { group, part };
  }

  setPalette(p: Palette) {
    this.palette = p;
    const set = (name: string, color: THREE.Color) => this.materials[name]?.color.copy(color);
    const [fire, , bolt] = p.spells;
    const night = mixed(p.dark, p.edge, 0.12);
    this.scene.background = night;
    (this.scene.fog as THREE.Fog).color.copy(night);
    set('stoneA', mixed(p.dim, p.edge, 0.25));
    set('stoneB', mixed(p.dim, p.edge, 0.5));
    set('floorA', mixed(p.dim, p.edge, 0.65));
    set('floorB', mixed(p.dim, p.edge, 0.85));
    set('iron', mixed(p.edge, p.dark, 0.35));
    set('ink', mixed(p.dark, p.edge, 0.1));
    set('white', mixed(p.light, p.light, 0));
    set('snow', mixed(p.light, p.dim, 0.04));
    set('wax', mixed(p.light, bolt, 0.22));
    set('steel', mixed(p.light, p.dim, 0.55));
    set('trim', mixed(bolt, p.dim, 0.3));
    set('felt', mixed(p.dark, p.spells[1], 0.3));
    set('carrot', mixed(fire, bolt, 0.4));
    set('wood', mixed(mixed(fire, p.dark, 0.5).getStyle(), p.dim, 0.35));
    set('flame', mixed(bolt, fire, 0.35));
    for (const light of [...this.torches, this.lamp]) light.color.copy(mixed(bolt, p.light, 0.12));
    this.hemi.color.setStyle(p.light);
    this.hemi.groundColor.setStyle(p.edge);
  }

  resize(width: number, height: number, ratio: number) {
    this.renderer.setPixelRatio(Math.min(2, ratio));
    this.renderer.setSize(Math.max(1, width), Math.max(1, height), false);
    this.camera.aspect = width / height;
    this.camera.fov = this.camera.aspect < 1.2 ? 64 : 54;
    this.camera.updateProjectionMatrix();
  }

  /** Puts every part back where it belongs, before it is moved for this frame. */
  private reset({ group, part }: Foe) {
    group.scale.setScalar(1);
    group.rotation.set(0, 0, 0);
    for (const [name, p] of Object.entries(part)) {
      const { home, turn } = p.userData as { home?: THREE.Vector3; turn?: THREE.Euler };
      p.userData.turn ??= p.rotation.clone();
      if (home) p.position.copy(home);
      if (turn) p.rotation.copy(turn);
      p.visible = true;
      p.scale.set(1, name === 'flame' ? 1.8 : 1, 1);
    }
  }

  private pose(quest: Quest, t: number) {
    const { foe, phase, age, spell, far } = quest;
    this.foes.forEach(({ group }, i) => (group.visible = i === foe && phase !== 'over'));
    const it = this.foes[foe];
    const { group, part } = it;
    this.reset(it);
    const walks = phase === 'come' && quest.pace !== null;
    const step = Math.sin(t * 5);
    group.position.set(0, 0, -(3.1 + far * 11));
    if (quest.pace === null) group.position.z -= 9 * (1 - ease(within(quest.here / 0.7)));
    if (foe !== 3) {
      group.position.y = Math.abs(Math.sin(t * (walks ? 5 : 1.6))) * (walks ? 0.1 : 0.03);
      group.rotation.z = Math.sin(t * (walks ? 5 : 1.3)) * (walks ? 0.05 : 0.02);
    } else if (walks) group.rotation.z = step * 0.03; // A door that shuffles closer.
    if (part.flame)
      part.flame.scale.multiplyScalar(1 + 0.08 * Math.sin(t * 17) + 0.05 * Math.sin(t * 31));
    if (part.legL) {
      part.legL.rotation.x = walks ? step * 0.4 : 0;
      part.legR.rotation.x = walks ? -step * 0.4 : 0;
    }

    if (phase === 'gone') {
      const k = within(age / 0.9);
      const e = ease(k);
      if (foe === 0) {
        for (const [name, low] of [
          ['low', 0.05],
          ['middle', 0.1],
          ['head', 0.12],
        ] as const) {
          const p = part[name];
          p.scale.set(1 + 0.75 * e, 1 - 0.93 * e, 1 + 0.75 * e);
          p.position.y += (low - p.position.y) * e;
        }
        part.hat.position.y += (0.22 - part.hat.position.y) * e * e;
        part.hat.rotation.z = 0.25 * e;
        for (const arm of [part.left, part.right]) {
          arm.position.y += (0.12 - arm.position.y) * e;
          arm.rotation.z += (Math.PI / 2 - arm.rotation.z) * e;
        }
      } else if (foe === 1) {
        part.flame.visible = k < 0.12;
        group.rotation.z = -0.12 * e;
        part.body.scale.y = 1 - 0.18 * e;
        part.wick.position.y -= 0.28 * e;
      } else if (foe === 2) {
        // Every piece falls to the floor on its own.
        Object.values(part).forEach((p, i) => {
          if (p.parent !== group) return;
          const down = within((age - 0.04 * i) / 0.55);
          const side = i % 2 ? 1 : -1;
          p.position.y += (0.16 - p.position.y) * down * down;
          p.position.x += side * (0.2 + 0.09 * i) * down;
          p.position.z += 0.25 * Math.sin(i * 2) * down;
          p.rotation.set(down * (1 + i * 0.4), i * down, down * side * 1.4);
        });
      } else part.hinge.rotation.y = -1.75 * e;
      // Then you walk past.
      if (age > 0.95) group.position.z += (4.6 + far * 11) * within((age - 0.95) / 0.5) ** 2;
    }
    if (phase === 'react') {
      const k = within(age / LASTS.react);
      const swell = Math.sin(Math.PI * k);
      const shake = Math.sin(age * 42) * (1 - k) ** 2;
      if (foe === 0 && spell === 1) group.scale.setScalar(1 + 0.32 * swell);
      if (foe === 0 && spell === 2) part.nose.rotation.y = ease(k) * Math.PI * 4;
      if (foe === 0 && spell === 3) {
        part.left.rotation.z = 1.1 + 0.9 * swell;
        part.right.rotation.z = -1.1 - 0.9 * swell;
      }
      if (foe === 1) part.flame.scale.multiplyScalar(1 + (spell === 0 ? 2.2 : 0.7) * swell);
      if (foe === 2 && spell === 3) part.head.rotation.x = -0.7 * swell;
      if (foe === 2 && spell === 1) group.rotation.y = 0.5 * Math.sin(age * 7) * (1 - k);
      if (foe === 3) group.scale.set(1 + (spell === 1 ? 0.12 : 0) * swell, 1, 1);
      group.position.x = 0.07 * shake;
    }
  }

  /** The line you drew, as a glowing tube. */
  private forge(drawing: Drawing, spell: Rune) {
    this.spell.traverse((o) => o instanceof THREE.Mesh && o.geometry.dispose());
    this.spell.clear();
    const path = new THREE.CatmullRomCurve3(
      drawing.map(([x, y], i) => new THREE.Vector3(x, -y, 0.0004 * i)),
    );
    const material = this.glow(`spell-${spell}`);
    material.color.copy(mixed(this.palette.spells[spell], this.palette.light, 0.25));
    this.spell.add(new THREE.Mesh(new THREE.TubeGeometry(path, 90, 0.035, 6), material));
  }

  draw({ quest, drawing, t, dt, calm }: View) {
    const { phase, age, far, spell } = quest;
    const at = -(3.1 + far * 11);
    if (phase !== this.before) {
      if (phase === 'gone' || phase === 'react') this.burst = 1;
      if (phase === 'gone') this.goal += PART;
      this.before = phase;
    }
    // Two parts look alike, so the corridor can start over without a jump.
    const go = age > 0.8 || phase !== 'gone' ? 1 - Math.exp(-dt * 3.2) : 0;
    const moving = this.goal - this.walked;
    this.walked += moving * go;
    if (this.walked >= 2 * PART) {
      this.walked -= 2 * PART;
      this.goal -= 2 * PART;
    }
    this.walls.position.z = this.walked + PART;
    this.flames.forEach((f, i) =>
      f.scale.set(1, 1 + 0.16 * Math.sin(t * 11 + i * 2) + 0.1 * Math.sin(t * 23 + i), 1),
    );
    this.torches.forEach((light, i) => {
      light.position.set(
        (i % 2 ? 1 : -1) * (WIDE - 0.6),
        2.4,
        this.walls.position.z - PART * (i + 1),
      );
      light.intensity = 8 + 0.7 * Math.sin(t * 9 + i * 3) + 0.4 * Math.sin(t * 21 + i);
    });

    this.pose(quest, t);

    const flies = phase === 'fly' && spell !== null && drawing !== null;
    this.spell.visible = flies;
    if (flies) {
      if (this.flying !== drawing) this.forge(drawing, spell);
      this.flying = drawing;
      const k = within(age / LASTS.fly);
      this.spell.position.set(0, EYE + 0.02 * k, -1.7 + (at + 0.7 + 1.7) * k * k);
      this.spell.scale.setScalar(0.72 + 0.4 * k);
      this.spell.rotation.z = calm ? 0 : k * k * 1.2;
    } else this.flying = null;

    this.burst = Math.max(0, this.burst - dt / 0.9);
    const b = this.burst;
    this.sparks.visible = b > 0;
    this.flash.intensity = flies ? 14 : 34 * b * b;
    if (spell !== null) {
      const color = mixed(this.palette.spells[spell], this.palette.light, 0.15);
      this.flash.color.copy(color);
      this.sparks.material.color.copy(color);
    }
    this.flash.position.set(0, EYE, flies ? this.spell.position.z : at + 1.3);
    if (b > 0) {
      const spots = this.sparks.geometry.getAttribute('position');
      const out = ease(1 - b);
      for (let i = 0; i < SPARKS; i++) {
        const [x, y, z] = this.drift.subarray(3 * i, 3 * i + 3);
        spots.setXYZ(
          i,
          x * 1.7 * out,
          EYE - 0.2 + y * 1.5 * out - 1.3 * (1 - b) ** 2,
          at + 0.7 + z * 0.9 * out,
        );
      }
      spots.needsUpdate = true;
      this.sparks.material.opacity = b;
    }

    const bob = calm ? 0 : Math.min(1, moving) * Math.sin(t * 9) * 0.05;
    this.camera.position.set(calm ? 0 : 0.03 * Math.sin(t * 0.6), EYE + bob, 0.6);
    this.camera.lookAt(0, 1.45, -6);
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.scene.traverse((o) => {
      if (o instanceof THREE.Mesh || o instanceof THREE.Points) o.geometry.dispose();
    });
    for (const material of Object.values(this.materials)) material.dispose();
    this.sparks.material.dispose();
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
