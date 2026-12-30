/**
 * The corridor in Three.js: stone, torches, the camera, and the goblin in the way.
 *
 * `Corridor.draw(view)` renders one frame of a Quest. The goblins are in `goblin.ts`, the spells
 * in `spells.ts`. All of it loads with a dynamic import, because three is large.
 */
import * as THREE from 'three';
import { random } from '../ghost/learner';
import { Goblin, ease, within, type Materials } from './goblin';
import { LASTS, type Quest } from './quest';
import { ALL, type Drawing } from './rune';
import { Spells, mixed } from './spells';

export interface Palette {
  dark: string;
  edge: string;
  light: string;
  dim: string;
  /** One color for each spell: fire, water, bolt, open. */
  spells: readonly string[];
  /** What goblins are made of. */
  skin: string;
}
export interface View {
  quest: Quest;
  /** The line you drew, which waits in front of you and flies as a spell. */
  drawing: Drawing | null;
  t: number;
  dt: number;
  calm: boolean;
}

const WIDE = 2.5;
const HIGH = 3.7;
const PART = 3.2;
const PARTS = 9;
const EYE = 1.55;
/** These have hard edges. Everything else is smooth. */
const STONE = /^(stone|floor|iron|wood|plank)/;

export class Corridor {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(56, 1, 0.1, 60);
  private materials: Record<string, THREE.MeshStandardMaterial | THREE.MeshBasicMaterial> = {};
  private walls = new THREE.Group();
  private flames: THREE.Mesh[] = [];
  private torches: THREE.PointLight[] = [];
  private goblins: Goblin[] = [];
  private spells: Spells;
  private hemi = new THREE.HemisphereLight();
  private lamp = new THREE.PointLight();
  private walked = 0;
  private goal = 0;
  private before: Quest['phase'] = 'come';
  /** Where the goblin is drawn, which follows the game softly when he runs back. */
  private at = -20;
  private bumps = 0;
  private shake = 0;
  private height = 400;
  private skins: Record<string, THREE.Color> = {};

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.3;
    this.scene.fog = new THREE.Fog(0, 6, 23);
    this.buildWalls();
    this.goblins = ALL.map((kind) => new Goblin(kind, this.use));
    for (const { group } of this.goblins) this.scene.add(group);
    this.spells = new Spells(WIDE, HIGH);
    this.lamp.position.set(0, 1.9, 0.4);
    this.lamp.intensity = 8;
    this.lamp.distance = 13;
    this.lamp.decay = 1.3;
    this.hemi.intensity = 0.75;
    this.scene.add(this.lamp, this.hemi, this.spells.group);
    this.setPalette(palette);
  }

  private use: Materials = (name, kind = 'rough') => {
    this.materials[name] ??=
      kind === 'glow'
        ? new THREE.MeshBasicMaterial(
            name === 'shade' ? { transparent: true, opacity: 0.45, depthWrite: false } : {},
          )
        : new THREE.MeshStandardMaterial({
            roughness: { rough: 0.85, metal: 0.35, ice: 0.12 }[kind],
            metalness: kind === 'metal' ? 0.6 : 0,
            flatShading: kind === 'ice' || STONE.test(name),
            transparent: kind === 'ice',
            opacity: kind === 'ice' ? 0.62 : 1,
          });
    return this.materials[name];
  };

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
          this.use('iron'),
        );
        const flame = new THREE.Mesh(
          new THREE.ConeGeometry(0.1, 0.36, 6),
          this.use('flame', 'glow'),
        );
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
      const mesh = new THREE.InstancedMesh(block, this.use(name), at.length);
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

  setPalette(p: Palette) {
    const set = (name: string, color: THREE.Color) => this.materials[name]?.color.copy(color);
    const [fire, water, bolt] = p.spells;
    const night = mixed(p.dark, p.edge, 0.12);
    this.scene.background = night;
    (this.scene.fog as THREE.Fog).color.copy(night);
    set('stoneA', mixed(p.dim, p.edge, 0.25));
    set('stoneB', mixed(p.dim, p.edge, 0.5));
    set('floorA', mixed(p.dim, p.edge, 0.65));
    set('floorB', mixed(p.dim, p.edge, 0.85));
    set('iron', mixed(p.edge, p.dark, 0.35));
    const skin = mixed(p.skin, p.dim, 0.42).getStyle();
    set('ink', mixed(p.dark, p.edge, 0.1));
    set('shade', mixed(p.dark, p.dark, 0));
    this.skins = {
      skin: mixed(skin, p.dark, 0.12),
      belly: mixed(skin, p.light, 0.3),
      inner: mixed(skin, p.dark, 0.42),
      nose: mixed(skin, fire, 0.3),
      cloth: mixed(mixed(fire, p.dark, 0.55).getStyle(), p.dim, 0.3),
    };
    for (const [name, color] of Object.entries(this.skins)) set(name, color);
    set('leather', mixed(mixed(bolt, p.dark, 0.65).getStyle(), p.dim, 0.15));
    set('brass', mixed(bolt, p.light, 0.1));
    set('tooth', mixed(p.light, bolt, 0.12));
    set('eye', mixed(p.light, bolt, 0.4));
    set('bone', mixed(p.light, bolt, 0.12));
    set('hollow', mixed(p.dark, p.dark, 0));
    set('steel', mixed(p.light, p.dim, 0.45));
    set('ice', mixed(water, p.light, 0.45));
    set('wood', mixed(mixed(fire, p.dark, 0.5).getStyle(), p.dim, 0.35));
    set('plank', mixed(mixed(fire, p.dark, 0.38).getStyle(), p.dim, 0.35));
    set('spark', mixed(bolt, p.light, 0.55));
    set('flame', mixed(bolt, fire, 0.35));
    for (const light of [...this.torches, this.lamp]) light.color.copy(mixed(bolt, p.light, 0.12));
    this.hemi.color.setStyle(p.light);
    this.hemi.groundColor.setStyle(p.edge);
    this.spells.setPalette(p);
  }

  resize(width: number, height: number, ratio: number) {
    this.renderer.setPixelRatio(Math.min(2, ratio));
    this.renderer.setSize(Math.max(1, width), Math.max(1, height), false);
    this.height = height * Math.min(2, ratio);
    this.camera.aspect = width / height;
    this.camera.fov = this.camera.aspect < 1.2 ? 64 : 54;
    this.camera.updateProjectionMatrix();
  }

  draw({ quest, drawing, t, dt, calm }: View) {
    const { phase, age, foe } = quest;
    if (phase !== this.before) {
      if (phase === 'gone') this.goal += PART;
      this.before = phase;
    }
    const walksOn = LASTS.gone[foe] - 0.55;
    // Two parts look alike, so the corridor can start over without a jump.
    const go = age > walksOn || phase !== 'gone' ? 1 - Math.exp(-dt * 3.2) : 0;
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

    // The goblin: he comes, and whatever is left of him stays behind when you walk on.
    const here = -(3.1 + quest.far * 11);
    if (quest.bumps > this.bumps) this.shake = 0.8;
    this.bumps = quest.bumps;
    const far = here - this.at;
    this.at = Math.abs(far) > 7 || !calm ? this.at + far * (1 - Math.exp(-dt * 9)) : here;
    if (quest.here < 0.1) this.at = here;
    let z = this.at;
    if (quest.pace === null) z -= 8 * (1 - ease(within(quest.here / 0.7)));
    const goblin = this.goblins[foe];
    this.goblins.forEach((g, i) => (g.group.visible = i === foe && phase !== 'over'));
    const { soot } = goblin.pose(quest, t, calm);
    if (phase === 'gone') z += (5 - this.at) * within((age - walksOn) / 0.5) ** 2;
    goblin.group.position.z = z;
    const cold = foe === 0 && phase !== 'gone' ? 0.45 : 0;
    for (const [name, color] of Object.entries(this.skins))
      this.materials[name].color
        .copy(color)
        .lerp(this.materials.ice.color, cold)
        .lerp(this.materials.ink.color, soot * 0.93);

    const scale = this.height / 2 / Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const hit = this.spells.draw({ quest, drawing, t, dt, calm, z, scale });
    this.shake = Math.max(this.shake * Math.exp(-dt * 5), hit);

    const bob = calm ? 0 : Math.min(1, moving) * Math.sin(t * 9) * 0.05;
    const shake = calm ? 0 : 0.07 * this.shake;
    this.camera.position.set(
      (calm ? 0 : 0.03 * Math.sin(t * 0.6)) + shake * Math.sin(t * 61),
      EYE + bob + shake * Math.sin(t * 47 + 1),
      0.6,
    );
    this.camera.lookAt(0, 1.32, -6);
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.scene.traverse((o) => {
      if (o instanceof THREE.Mesh || o instanceof THREE.Points) o.geometry.dispose();
    });
    for (const material of Object.values(this.materials)) material.dispose();
    this.spells.dispose();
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
