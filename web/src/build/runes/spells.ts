/**
 * The four spells: the line you drew waits in front of you, travels its own way and does its own
 * damage. Fire flies and bursts, water rolls down the corridor, lightning falls from the ceiling,
 * and "open" opens the floor. What it does to the goblin's body is in `goblin.ts`.
 */
import * as THREE from 'three';
import { random } from '../ghost/learner';
import { ease, ramp, within } from './goblin';
import { LASTS, type Quest } from './quest';
import type { Drawing, Rune } from './rune';
import { Sparks } from './sparks';
import type { Palette } from './world';

export const mixed = (a: string, b: string, t: number) =>
  new THREE.Color().setStyle(a).lerp(new THREE.Color().setStyle(b), t);

/** Where a rune waits until you cast it. */
const HAND = new THREE.Vector3(0, 0.98, -1.35);
const EYE = 1.5;
const [FIRE, WATER, BOLT, OPEN] = [0, 1, 2, 3] as const;
type Spot = [number, number, number];

export interface Moment {
  quest: Quest;
  drawing: Drawing | null;
  t: number;
  dt: number;
  calm: boolean;
  /** Where the goblin stands. */
  z: number;
  /** How many pixels one meter takes at one meter from the eye. */
  scale: number;
}

export class Spells {
  readonly group = new THREE.Group();
  private glow = new Sparks(520, true);
  private soft = new Sparks(320, false);
  private light = new THREE.PointLight();
  private rune = new THREE.Group();
  private runeInk = new THREE.MeshBasicMaterial({ toneMapped: false });
  private forged: Drawing | null = null;
  private halo: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private ball: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private shock: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private wave: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshStandardMaterial>;
  private bolts: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>[];
  private hole = new THREE.Group();
  private disc: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private ring: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private beam: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private colors = {
    spells: [] as THREE.Color[],
    hot: new THREE.Color(),
    white: new THREE.Color(),
    ash: new THREE.Color(),
    smoke: new THREE.Color(),
    foam: new THREE.Color(),
    deep: new THREE.Color(),
  };
  private next = random(4);
  private owed: Record<string, number> = {};
  private before = '';
  /** Seconds since the rune was drawn, and until the lightning moves. */
  private held = 0;
  private jump = 0;
  private marks = new Set<string>();

  constructor(
    private readonly wide: number,
    private readonly high: number,
  ) {
    const add = {
      toneMapped: false,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    } as const;
    const fades = (shape: THREE.BufferGeometry, k: (x: number, y: number) => number) => {
      const at = shape.getAttribute('position');
      const shade = Array.from({ length: at.count }, (_, i) => k(at.getX(i), at.getY(i)));
      shape.setAttribute(
        'color',
        new THREE.Float32BufferAttribute(
          shade.flatMap((v) => [v, v, v]),
          3,
        ),
      );
      return shape;
    };
    this.halo = new THREE.Mesh(
      fades(new THREE.RingGeometry(0, 1, 32, 8), (x, y) => Math.max(0, 1 - Math.hypot(x, y)) ** 2),
      new THREE.MeshBasicMaterial({ ...add, vertexColors: true }),
    );
    this.ball = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1, 2),
      new THREE.MeshBasicMaterial({ transparent: true, toneMapped: false }),
    );
    this.shock = new THREE.Mesh(
      fades(new THREE.RingGeometry(0.7, 1, 48, 6), (x, y) =>
        Math.max(0, 1 - Math.abs(Math.hypot(x, y) - 0.87) / 0.14),
      ),
      new THREE.MeshBasicMaterial({ ...add, vertexColors: true, side: THREE.DoubleSide }),
    );
    const sheet = new THREE.PlaneGeometry(1, 1, 30, 14);
    sheet.setAttribute(
      'color',
      new THREE.BufferAttribute(new Float32Array(sheet.getAttribute('position').count * 3), 3),
    );
    this.wave = new THREE.Mesh(
      sheet,
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        transparent: true,
        opacity: 0.86,
        roughness: 0.18,
        side: THREE.DoubleSide,
      }),
    );
    this.wave.frustumCulled = false;
    this.bolts = [0, 1].map(
      () =>
        new THREE.Mesh(
          new THREE.BufferGeometry(),
          new THREE.MeshBasicMaterial({ ...add, side: THREE.DoubleSide }),
        ),
    );
    this.disc = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial());
    this.ring = new THREE.Mesh(
      new THREE.TorusGeometry(1, 0.045, 8, 56),
      new THREE.MeshBasicMaterial({ toneMapped: false }),
    );
    this.disc.rotation.x = this.ring.rotation.x = -Math.PI / 2;
    this.disc.position.y = 0.04;
    this.ring.position.y = 0.06;
    this.beam = new THREE.Mesh(
      fades(
        new THREE.CylinderGeometry(1.12, 1, 1, 40, 6, true).translate(0, 0.5, 0),
        (_, y) => Math.max(0, 1 - y) ** 1.6,
      ),
      new THREE.MeshBasicMaterial({ ...add, vertexColors: true, side: THREE.DoubleSide }),
    );
    this.hole.add(this.disc, this.ring, this.beam);
    this.light.distance = 11;
    this.light.decay = 1.3;
    this.group.add(
      this.rune,
      this.halo,
      this.ball,
      this.shock,
      this.wave,
      ...this.bolts,
      this.hole,
      this.light,
      this.soft.points,
      this.glow.points,
    );
  }

  setPalette(p: Palette) {
    const c = this.colors;
    c.spells = p.spells.map((s) => mixed(s, p.light, 0.04));
    c.hot.copy(mixed(p.spells[BOLT], p.spells[FIRE], 0.18));
    c.white.setStyle(p.light);
    c.ash.copy(mixed(p.dark, p.dim, 0.35));
    c.smoke.copy(mixed(p.dim, p.dark, 0.35));
    c.foam.copy(mixed(p.light, p.spells[WATER], 0.18));
    c.deep.copy(mixed(p.spells[WATER], p.dark, 0.72));
    this.disc.material.color.copy(mixed(p.dark, p.dark, 0)).multiplyScalar(0.25);
  }

  // ── Small helpers ──
  private spread(k: number) {
    return (this.next() * 2 - 1) * k;
  }
  /** How many dots to make in this frame, for so many a second. */
  private rate(name: string, each: number, dt: number) {
    const due = (this.owed[name] ?? 0) + each * dt;
    this.owed[name] = due % 1;
    return Math.floor(due);
  }
  /** True once for each cast. */
  private once(name: string) {
    if (this.marks.has(name)) return false;
    this.marks.add(name);
    return true;
  }
  private times(n: number, make: () => void) {
    for (let i = 0; i < n; i++) make();
  }

  /** The line you drew, as a glowing tube. */
  private forge(drawing: Drawing) {
    if (this.forged === drawing) return;
    this.forged = drawing;
    this.rune.traverse((o) => o instanceof THREE.Mesh && o.geometry.dispose());
    this.rune.clear();
    const path = new THREE.CatmullRomCurve3(
      drawing.map(([x, y], i) => new THREE.Vector3(x, -y, 0.0004 * i)),
    );
    this.rune.add(new THREE.Mesh(new THREE.TubeGeometry(path, 90, 0.055, 7), this.runeInk));
  }
  private onRune(): Spot {
    const line = this.forged!;
    const [x, y] = line[Math.floor(this.next() * line.length)];
    const p = this.rune.localToWorld(new THREE.Vector3(x, -y, 0));
    return [p.x, p.y, p.z];
  }

  draw(m: Moment): number {
    const { quest, drawing, dt, t, calm } = m;
    const { phase, age, spell, loaded } = quest;
    const { colors, light } = this;
    let shake = 0;
    this.held = loaded === null ? 0 : this.held + dt;
    const now = `${phase} ${quest.casts}`;
    if (now !== this.before) {
      if (phase === 'fly') this.marks.clear();
      this.before = now;
    }
    for (const part of [this.rune, this.halo, this.ball, this.shock, this.wave, this.hole])
      part.visible = false;
    for (const bolt of this.bolts) bolt.visible = false;
    light.intensity = 0;

    if (drawing && loaded !== null && phase === 'come') {
      this.forge(drawing);
      this.wait(loaded, t, dt, calm);
    }
    if (quest.foe === WATER && phase !== 'gone' && phase !== 'over')
      this.times(this.rate('hair', 30, dt), () =>
        this.glow.emit({
          at: [this.spread(0.25), 1.95 + this.spread(0.15), m.z + 0.15],
          go: [this.spread(0.2), 0.5, 0],
          color: this.next() < 0.5 ? colors.hot : colors.spells[FIRE],
          size: 0.1,
          grow: 0.02,
          life: 0.8,
          lift: 0.8,
        }),
      );
    const hits = phase === 'gone' || phase === 'react';
    if (spell !== null && (phase === 'fly' || hits)) {
      const color = colors.spells[spell];
      light.color.copy(color);
      this.halo.material.color.copy(color);
      this.shock.material.color.copy(color);
      this.runeInk.color.copy(color).lerp(colors.white, 0.12);
      if (drawing) this.forge(drawing);
      const k = phase === 'fly' ? within(age / LASTS.fly[spell]) : 1;
      const right = phase === 'gone';
      const go = [this.fire, this.water, this.bolt, this.open][spell];
      shake = go.call(this, k, hits ? age : -1, right, m);
    }
    this.glow.step(dt, m.scale);
    this.soft.step(dt, m.scale);
    return shake;
  }

  /** The rune hangs in front of you and shows what it is made of. */
  private wait(spell: Rune, t: number, dt: number, calm: boolean) {
    const { rune, halo, light, colors } = this;
    const color = colors.spells[spell];
    const k = ease(within(this.held / 0.45));
    rune.visible = halo.visible = true;
    rune.position.set(0, EYE + (HAND.y - EYE) * k + (calm ? 0 : 0.02 * Math.sin(t * 2.6)), HAND.z);
    rune.scale.setScalar(0.82 + (0.32 - 0.82) * k);
    rune.rotation.set(0, calm ? 0 : 0.35 * Math.sin(t * 1.8) * k, 0);
    this.runeInk.color.copy(color).lerp(colors.white, 0.14 + 0.1 * Math.sin(t * 5));
    halo.position.copy(rune.position).setZ(HAND.z - 0.05);
    halo.scale.setScalar(0.62 + 0.05 * Math.sin(t * 5));
    halo.material.color.copy(color);
    halo.material.opacity = 0.55 * k;
    light.color.copy(color);
    light.position.copy(rune.position);
    light.intensity = 3 * k;
    rune.updateMatrixWorld();
    const n = this.rate('wait', [55, 34, 40, 34][spell], dt);
    this.times(n, () => {
      const at = this.onRune();
      if (spell === FIRE)
        this.glow.emit({
          at,
          go: [this.spread(0.05), 0.25, 0],
          color: this.next() < 0.4 ? colors.hot : color,
          size: 0.075,
          grow: 0.01,
          life: 0.6,
          lift: 0.5,
        });
      else if (spell === WATER)
        this.glow.emit({
          at,
          go: [0, -0.05, 0],
          color,
          size: 0.05,
          grow: 0.02,
          life: 0.7,
          lift: -1.4,
        });
      else if (spell === BOLT)
        this.glow.emit({
          at,
          go: [this.spread(1.1), this.spread(1.1), 0],
          color: colors.hot,
          size: 0.045,
          life: 0.18,
        });
      else {
        const { x, y } = rune.position;
        const go: Spot = [-(at[1] - y) * 1.6, (at[0] - x) * 1.6, 0.1];
        this.glow.emit({ at, go, color, size: 0.06, grow: 0.01, life: 0.9 });
      }
    });
  }

  // ── Fire: a ball that flies, bursts, and leaves flames ──
  private fire(k: number, hit: number, right: boolean, { dt, t, z, calm }: Moment): number {
    const { colors, ball, halo, light, shock } = this;
    const color = colors.spells[FIRE];
    if (hit < 0) {
      // It pulls back for a moment, and then it goes.
      const back = ramp(k, 0, 0.22);
      const go = ramp(k, 0.2, 1) ** 1.7;
      const at = new THREE.Vector3(
        0,
        HAND.y + 0.25 * back + (1.15 - HAND.y - 0.25) * go + 0.25 * Math.sin(Math.PI * go),
        HAND.z + 0.18 * back + (z + 0.45 - HAND.z - 0.18) * go,
      );
      const grown = 0.07 + 0.15 * ramp(k, 0, 0.5);
      this.rune.visible = k < 0.3;
      this.rune.position.copy(at);
      this.rune.scale.setScalar(0.27 * (1 - ramp(k, 0.05, 0.3)));
      ball.visible = halo.visible = true;
      ball.position.copy(at);
      ball.rotation.set(t * 7, t * 9, 0);
      ball.scale.set(grown, grown * (1 + 0.12 * Math.sin(t * 40)), grown);
      ball.material.color.copy(colors.hot);
      ball.material.opacity = 1;
      halo.position.copy(at);
      halo.scale.setScalar(grown * 4.5);
      halo.material.opacity = 1;
      light.position.copy(at);
      light.color.copy(colors.hot);
      light.intensity = 9;
      this.times(this.rate('trail', 260, dt), () =>
        this.glow.emit({
          at: [at.x + this.spread(grown), at.y + this.spread(grown), at.z + this.spread(grown)],
          go: [this.spread(0.5), 0.3 + this.spread(0.4), 1.2],
          color: this.next() < 0.3 ? colors.hot : color,
          size: 0.3,
          grow: 0.03,
          life: 0.42,
          lift: 1.2,
          alpha: 0.45,
        }),
      );
      return 0;
    }
    if (this.once('burst')) {
      this.times(90, () => {
        const [a, up, fast] = [this.next() * 6.283, this.next(), 1.4 + 3.6 * this.next()];
        this.glow.emit({
          at: [0, 1.1, z + 0.4],
          go: [Math.cos(a) * fast, (up - 0.25) * fast, Math.sin(a) * fast * 0.7],
          color: this.next() < 0.4 ? colors.hot : color,
          size: 0.1 + 0.22 * this.next(),
          grow: 0.02,
          life: 0.45 + 0.6 * this.next(),
          lift: -1.5,
          drag: 2.4,
        });
      });
      this.times(14, () =>
        this.soft.emit({
          at: [this.spread(0.4), 1.1 + this.spread(0.4), z + 0.1],
          go: [this.spread(0.7), 0.5 + this.next(), 0],
          color: colors.smoke,
          size: 0.35,
          grow: 1.1,
          life: 1.1,
          drag: 1,
          alpha: 0.35,
        }),
      );
      if (right)
        this.times(42, () =>
          this.soft.emit({
            at: [this.spread(0.35), 0.9 + this.spread(0.6), z + 0.35],
            go: [this.spread(3.4), 1 + 2.6 * this.next(), 0.6 + 1.6 * this.next()],
            color: this.next() < 0.5 ? colors.foam : colors.spells[WATER],
            size: 0.05 + 0.1 * this.next(),
            grow: 0.03,
            life: 1.1,
            lift: -8,
          }),
        );
    }
    const boom = within(hit / 0.45);
    shock.visible = halo.visible = boom < 1;
    shock.position.set(0, 1.1, z + 0.6);
    shock.rotation.set(0, 0, 0);
    shock.scale.setScalar(0.3 + 2.1 * ease(boom));
    shock.material.opacity = (1 - boom) ** 1.5;
    halo.position.set(0, 1.1, z + 0.7);
    halo.scale.setScalar(1.1 + 1.6 * ease(boom));
    halo.material.color.copy(colors.hot);
    halo.material.opacity = (calm ? 0.35 : 0.7) * (1 - boom) ** 2;
    light.position.set(0, 1.3, z + 1.1);
    const burns = right ? 1 - ramp(hit, 1.5, 2) : 0.6 * (1 - ramp(hit, 0.6, 1));
    light.color.copy(colors.hot);
    light.intensity = 26 * (1 - boom) ** 2 + 7 * burns * (1 + 0.15 * Math.sin(t * 31));
    this.times(this.rate('burn', (right ? 420 : 220) * burns, dt), () =>
      this.glow.emit({
        at: [this.spread(0.4), 0.2 + 1.5 * this.next(), z + 0.62 + this.spread(0.15)],
        go: [this.spread(0.25), 0.7, 0],
        color: this.next() < 0.35 ? colors.hot : color,
        size: 0.5,
        grow: 0.08,
        life: 0.55,
        lift: 1.8,
        alpha: 0.85,
      }),
    );
    if (right) {
      this.times(this.rate('smoke', 22 * (1 - ramp(hit, 1.6, 2.6)), dt), () =>
        this.soft.emit({
          at: [this.spread(0.2), hit > 1.8 ? 0.3 : 1.6, z],
          go: [this.spread(0.15), 0.7, 0],
          color: colors.smoke,
          size: 0.2,
          grow: 0.8,
          life: 1.2,
          alpha: 0.3,
        }),
      );
      this.times(this.rate('ash', hit > 1.6 && hit < 2 ? 190 : 0, dt), () =>
        this.soft.emit({
          at: [this.spread(0.35), 0.2 + 1.3 * this.next(), z + 0.2],
          go: [this.spread(0.6), 0, this.spread(0.4)],
          color: colors.ash,
          size: 0.07,
          grow: 0.05,
          life: 1,
          lift: -3.5,
        }),
      );
    }
    return hit < 0.1 ? 0.9 : 0;
  }

  // ── Water: a wave as wide as the corridor ──
  private water(k: number, hit: number, right: boolean, { dt, t, z }: Moment): number {
    const { colors, rune, wave, light } = this;
    const color = colors.spells[WATER];
    const start = -1.9;
    const end = z + 0.15;
    // The rune drops to the floor, and the wave rises from there.
    const falls = ramp(k, 0, 0.28);
    rune.visible = falls < 1;
    rune.position.set(0, HAND.y - HAND.y * falls * falls, HAND.z + (start - HAND.z) * falls);
    rune.scale.setScalar(0.27 + 0.2 * falls);
    rune.rotation.set(-1.2 * falls, 0, 0);
    light.position.set(0, 1.6, start);
    light.intensity = 6;
    if (falls < 1) return 0;
    if (this.once('splash'))
      this.times(40, () =>
        this.soft.emit({
          at: [this.spread(0.4), 0.1, start],
          go: [this.spread(2), 1 + 2 * this.next(), this.spread(0.8)],
          color: colors.foam,
          size: 0.08,
          grow: 0.03,
          life: 0.7,
          lift: -7,
        }),
      );
    const run = ramp(k, 0.28, 1);
    const gone = right ? ramp(hit, 1.4, 2) : ramp(hit, 0, 0.5);
    const at = hit < 0 ? start + (end - start) * run ** 1.3 : right ? end - 6.1 * hit ** 1.55 : end;
    const tall = (0.25 + 1.55 * ease(run)) * (1 - gone);
    wave.visible = tall > 0.02;
    const spots = wave.geometry.getAttribute('position') as THREE.BufferAttribute;
    const shades = wave.geometry.getAttribute('color') as THREE.BufferAttribute;
    const shade = new THREE.Color();
    for (let i = 0; i < spots.count; i++) {
      const [u, v] = [(i % 31) / 30, 1 - Math.floor(i / 31) / 14];
      const x = (u - 0.5) * 2 * this.wide;
      const bumpy =
        1 +
        0.12 * Math.sin(x * 2.6 + t * 6) +
        0.07 * Math.sin(x * 6.1 - t * 9) -
        0.05 * x * x * 0.4;
      const up = 1 - (1 - Math.min(1, v / 0.78)) ** 2 - (v > 0.78 ? 3 * (v - 0.78) ** 2 : 0);
      const lean = 1.5 * (1 - v) ** 1.6 - 0.75 * v * v;
      spots.setXYZ(i, x, tall * up * bumpy, at + lean * (0.6 + 0.4 * tall));
      const foam = within(
        (v - 0.72) * 3.4 + 0.35 * Math.sin(x * 9 + t * 7) * Math.sin(x * 4.3 - t * 5),
      );
      const line = 0.35 * within(Math.sin(v * 21 - t * 9 + Math.sin(x * 3) * 1.4) * 2 - 1.1);
      shade
        .copy(colors.deep)
        .lerp(color, 0.55 * v * v)
        .lerp(colors.foam, Math.min(1, foam + line));
      shades.setXYZ(i, shade.r, shade.g, shade.b);
    }
    spots.needsUpdate = shades.needsUpdate = true;
    wave.geometry.computeVertexNormals();
    light.position.set(0, 2.3, at + 1.8);
    light.intensity = 5 * (1 - gone);
    this.times(this.rate('foam', 210 * (1 - gone) * Math.min(1, tall), dt), () => {
      this.soft.emit({
        at: [this.spread(this.wide * 0.9), tall * (0.85 + 0.2 * this.next()), at - 0.3],
        go: [this.spread(0.6), 0.6 + 1.3 * this.next(), -1.5 - 2 * this.next()],
        color: this.next() < 0.6 ? colors.foam : color,
        size: 0.05 + 0.09 * this.next(),
        grow: 0.02,
        life: 0.7,
        lift: -6,
      });
    });
    if (hit >= 0 && this.once('hit')) {
      this.times(70, () =>
        this.soft.emit({
          at: [this.spread(0.8), 0.4 + 1.2 * this.next(), z + 0.3],
          go: [this.spread(3), 1 + 3 * this.next(), this.spread(1.6)],
          color: this.next() < 0.6 ? colors.foam : color,
          size: 0.06 + 0.12 * this.next(),
          grow: 0.03,
          life: 0.9,
          lift: -7,
        }),
      );
      // Water on fire makes steam.
      if (right)
        this.times(26, () =>
          this.soft.emit({
            at: [this.spread(0.5), 1.5 + this.spread(0.4), z],
            go: [this.spread(0.8), 0.8 + this.next(), -0.8],
            color: colors.white,
            size: 0.4,
            grow: 1.5,
            life: 1.5,
            drag: 1,
            alpha: 0.28,
          }),
        );
    }
    // What stays: a wet corridor that drips.
    if (hit > 0.2)
      this.times(this.rate('drip', 26 * (1 - ramp(hit, 1.2, 1.9)), dt), () =>
        this.glow.emit({
          at: [this.spread(this.wide * 0.8), 0.04, z + 1.6 + this.spread(1.6)],
          color,
          size: 0.05,
          grow: 0.28,
          life: 0.5,
          alpha: 0.5,
        }),
      );
    return hit >= 0 && hit < 0.1 ? 0.6 : run > 0 && hit < 0 ? 0.18 : 0;
  }

  // ── Bolt: up to the ceiling, and down again with everything ──
  private bolt(k: number, hit: number, right: boolean, { dt, z, calm }: Moment): number {
    const { colors, rune, light, halo } = this;
    if (hit < 0) {
      const up = k * k;
      rune.visible = halo.visible = true;
      rune.position.set(0, HAND.y + (this.high - 0.7 - HAND.y) * up, HAND.z + (z - HAND.z) * up);
      rune.scale.setScalar(0.27 + 0.3 * k);
      rune.rotation.set(0, 7 * k * (calm ? 0 : 1), 0);
      halo.position.copy(rune.position);
      halo.scale.setScalar(0.6 + 0.8 * k);
      halo.material.opacity = 0.8;
      light.position.copy(rune.position);
      light.intensity = 8 + 10 * k;
      this.times(this.rate('up', 140, dt), () =>
        this.glow.emit({
          at: [
            rune.position.x + this.spread(0.2),
            rune.position.y + this.spread(0.2),
            rune.position.z,
          ],
          go: [this.spread(1.5), this.spread(1.5), 0],
          color: colors.hot,
          size: 0.07,
          life: 0.25,
        }),
      );
      return 0;
    }
    const lasts = right ? 1.2 : 0.75;
    const on = hit < lasts;
    this.jump -= dt;
    if (on && (this.jump <= 0 || this.once('strike'))) {
      this.jump = calm ? 0.45 : 0.085;
      this.strike(z);
    }
    for (const bolt of this.bolts) bolt.visible = on;
    halo.visible = on;
    halo.position.set(0, 1.1, z + 0.4);
    halo.scale.setScalar(1.5);
    halo.material.opacity = 0.35;
    // The room lights up once and dims slowly: no flicker.
    light.position.set(0, 2.2, z + 1.2);
    light.intensity = (calm ? 14 : 44) * (1 - within(hit / lasts)) ** 1.4 + (on ? 7 : 0);
    this.times(this.rate('arc', on ? 190 : 0, dt), () => {
      const a = this.next() * 6.283;
      this.glow.emit({
        at: [0.3 * Math.cos(a), 0.3 + 1.4 * this.next(), z + 0.3],
        go: [Math.cos(a) * 2.6, 1.6 * this.next(), Math.sin(a) * 1.4],
        color: this.next() < 0.5 ? colors.white : colors.spells[BOLT],
        size: 0.07,
        grow: 0.02,
        life: 0.5,
        lift: -6,
      });
    });
    if (right) {
      this.times(this.rate('smoke', 26 * ramp(hit, 0.9, 1.2) * (1 - ramp(hit, 2, 2.5)), dt), () =>
        this.soft.emit({
          at: [this.spread(0.25), hit > 2 ? 0.4 : 1.2 + this.spread(0.5), z],
          go: [this.spread(0.15), 0.7, 0],
          color: colors.smoke,
          size: 0.16,
          grow: 0.7,
          life: 1.2,
          alpha: 0.4,
        }),
      );
      if (hit > 2.12 && this.once('thud')) {
        this.times(24, () =>
          this.soft.emit({
            at: [this.spread(0.6), 0.08, z - 0.8 + this.spread(0.9)],
            go: [this.spread(1.6), 0.5, this.spread(1)],
            color: colors.smoke,
            size: 0.2,
            grow: 0.7,
            life: 0.8,
            drag: 2,
            alpha: 0.4,
          }),
        );
        return 0.45;
      }
    }
    return hit < 0.12 ? 1 : 0;
  }
  /** Draws the lightning again: a bright core and a wide glow around it. */
  private strike(z: number) {
    const { colors } = this;
    const lines: Spot[][] = [];
    const line = (from: Spot, to: Spot, parts: number, wild: number) => {
      const points: Spot[] = [];
      for (let i = 0; i <= parts; i++) {
        const k = i / parts;
        const free = i && i < parts ? wild : 0;
        points.push([
          from[0] + (to[0] - from[0]) * k + this.spread(free),
          from[1] + (to[1] - from[1]) * k + this.spread(free * 0.4),
          from[2] + (to[2] - from[2]) * k,
        ]);
      }
      lines.push(points);
      return points;
    };
    const main = line([this.spread(0.7), this.high, z + 0.35], [0, 1.65, z + 0.35], 7, 0.3);
    for (const s of [-1, 1]) {
      const from = main[2 + Math.floor(this.next() * 3)];
      line(from, [s * (0.9 + 0.9 * this.next()), 0.6 + this.next() * 1.6, z + 0.3], 5, 0.18);
      line([s * 0.35, 1.2, z + 0.4], [s * (0.5 + 0.6 * this.next()), 0.02, z + 0.5], 5, 0.14);
    }
    this.bolts.forEach((mesh, b) => {
      const spots: number[] = [];
      for (const [n, points] of lines.entries())
        for (let i = 1; i < points.length; i++) {
          const [p, q] = [points[i - 1], points[i]];
          const long = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
          const w = (n ? 0.018 : 0.035) * (b ? 3 : 1);
          const [x, y] = [(-(q[1] - p[1]) / long) * w, ((q[0] - p[0]) / long) * w];
          const four: Spot[] = [
            [p[0] - x, p[1] - y, p[2]],
            [p[0] + x, p[1] + y, p[2]],
            [q[0] + x, q[1] + y, q[2]],
            [q[0] - x, q[1] - y, q[2]],
          ];
          for (const c of [0, 1, 2, 0, 2, 3]) spots.push(...four[c]);
        }
      mesh.geometry.dispose();
      mesh.geometry = new THREE.BufferGeometry();
      mesh.geometry.setAttribute('position', new THREE.Float32BufferAttribute(spots, 3));
      mesh.material.color.copy(b ? colors.spells[BOLT] : colors.white);
      mesh.material.opacity = b ? 0.42 : 1;
    });
  }

  // ── Open: the rune lies down on the floor, and the floor is not there anymore ──
  private open(k: number, hit: number, right: boolean, { dt, t, z, calm }: Moment): number {
    const { colors, rune, hole, light, ring, beam } = this;
    const color = colors.spells[OPEN];
    const go = ease(k);
    const wide = right ? 0.95 : 0.8;
    const shuts = right ? ramp(hit, 1.85, 2.1) : ramp(hit, 0.95, 1.2);
    const size = hit < 0 ? 0 : wide * ease(ramp(hit, 0, 0.3)) * (1 - shuts);
    rune.visible = hit < 0 || size > 0.02;
    rune.position.set(0, HAND.y + (0.05 - HAND.y) * go * go, HAND.z + (z - HAND.z) * go);
    rune.rotation.set(-(Math.PI / 2) * ramp(k, 0, 0.7), 0, calm ? 0 : 2.2 * t * go);
    rune.scale.setScalar(hit < 0 ? 0.27 + 0.5 * go : size * 0.62);
    if (hit >= 0) rune.position.y = 0.06;
    hole.visible = size > 0.01;
    hole.position.set(0, 0, z);
    hole.scale.set(size || 1, 1, size || 1);
    ring.material.color.copy(color).lerp(colors.white, 0.25);
    beam.material.color.copy(color);
    beam.material.opacity = 0.5;
    beam.scale.y = 1.1 + 0.12 * Math.sin(t * 5);
    light.position.set(0, hit < 0 ? rune.position.y + 0.3 : 0.5, z + (hit < 0 ? 0 : 0.5));
    if (hit < 0) light.position.z = rune.position.z;
    light.intensity = hit < 0 ? 7 : 9 * size;
    this.times(this.rate('spin', hit < 0 ? 110 : 130 * size, dt), () => {
      const a = this.next() * 6.283;
      if (hit < 0)
        this.glow.emit({
          at: this.around(rune.position, 0.4 * go + 0.15, a),
          go: [-Math.sin(a), 0.3, Math.cos(a)],
          color,
          size: 0.08,
          grow: 0.01,
          life: 0.5,
        });
      else {
        // Around the edge, and a little up.
        const r = size * 1.05;
        this.glow.emit({
          at: [r * Math.cos(a), 0.06, z + r * Math.sin(a)],
          go: [-Math.sin(a) * 1.5 - Math.cos(a) * 0.5, 0.35, Math.cos(a) * 1.5 - Math.sin(a) * 0.5],
          color: this.next() < 0.25 ? colors.white : color,
          size: 0.1,
          grow: 0.01,
          life: 0.8,
          lift: 0.6,
        });
      }
    });
    if (shuts === 1 && this.once('shut')) {
      this.times(36, () => {
        const a = this.next() * 6.283;
        this.glow.emit({
          at: [0, 0.08, z],
          go: [Math.cos(a) * 1.8, 1.4 * this.next(), Math.sin(a) * 1.8],
          color,
          size: 0.12,
          grow: 0.02,
          life: 0.6,
          drag: 2,
        });
      });
      if (right) return 0.4;
    }
    return hit >= 0 && hit < 0.1 ? 0.35 : 0;
  }
  private around(p: THREE.Vector3, r: number, a: number): Spot {
    return [p.x + r * Math.cos(a), p.y, p.z + r * Math.sin(a)];
  }

  dispose() {
    this.glow.dispose();
    this.soft.dispose();
    this.runeInk.dispose();
    this.group.traverse((o) => {
      if (o instanceof THREE.Mesh) (o.material as THREE.Material).dispose();
    });
  }
}
