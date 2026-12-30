/**
 * The goblins: one body with joints, four outfits, and everything they do with it. They walk,
 * laugh, get hit, and stop in four different ways. The spells themselves are in `spells.ts`.
 */
import * as THREE from 'three';
import { LASTS, type Quest } from './quest';
import type { Rune } from './rune';

export type Materials = (
  name: string,
  kind?: 'rough' | 'metal' | 'glow' | 'ice',
) => THREE.Material & { color: THREE.Color };

export const within = (t: number) => Math.min(1, Math.max(0, t));
export const ease = (t: number) => 1 - (1 - t) ** 3;
/** 0 before `from`, 1 after `to`. */
export const ramp = (t: number, from: number, to: number) => within((t - from) / (to - from));

const JOINTS = {
  turn: [0, 0.85, 0],
  hips: [0, -0.33, 0],
  chest: [0, 0.12, 0],
  head: [0, 0.62, 0.08],
  jaw: [0, -0.15, 0.29],
  earL: [-0.33, 0.05, 0],
  earR: [0.33, 0.05, 0],
  eyes: [0, 0.08, 0.27],
  armL: [-0.27, 0.36, 0.02],
  armR: [0.27, 0.36, 0.02],
  foreL: [0, -0.3, 0],
  foreR: [0, -0.3, 0],
  legL: [-0.14, 0, 0],
  legR: [0.14, 0, 0],
  shinL: [0, -0.25, 0],
  shinR: [0, -0.25, 0],
  /** Hat, hair or lid: whatever sits on the head. */
  top: [0, 0.2, 0],
  /** The door, in front of him. */
  door: [-0.08, 0.02, 0.5],
} as const;
type Joint = keyof typeof JOINTS;
const HANGS: Partial<Record<Joint, Joint>> = {
  hips: 'turn',
  chest: 'hips',
  head: 'chest',
  jaw: 'head',
  earL: 'head',
  earR: 'head',
  eyes: 'head',
  top: 'head',
  armL: 'chest',
  armR: 'chest',
  foreL: 'armL',
  foreR: 'armR',
  legL: 'hips',
  legR: 'hips',
  shinL: 'legL',
  shinR: 'legR',
  door: 'chest',
};

export class Goblin {
  readonly group = new THREE.Group();
  readonly j = {} as Record<Joint, THREE.Group>;
  /** Everything but the skeleton. */
  private flesh: THREE.Object3D[] = [];
  private bones: THREE.Object3D[] = [];
  /** The ice of the frozen one. */
  readonly ice: THREE.Object3D[] = [];
  private flames: THREE.Object3D[] = [];
  /** What is left of a burnt goblin: a heap, and two eyes that take a moment to notice. */
  private ash = new THREE.Group();
  private leftEyes = new THREE.Group();
  private shadow: THREE.Mesh;

  constructor(
    readonly kind: Rune,
    private readonly use: Materials,
  ) {
    for (const [name, at] of Object.entries(JOINTS) as [Joint, readonly number[]][]) {
      this.j[name] = new THREE.Group();
      this.j[name].position.set(at[0], at[1], at[2]);
      const on = HANGS[name];
      (on ? this.j[on] : this.group).add(this.j[name]);
    }
    this.body();
    this.skeleton();
    [this.frozen, this.burning, this.tin, this.behindDoor][kind].call(this);

    const heap = new THREE.Mesh(new THREE.ConeGeometry(0.5, 0.24, 9), use('ink'));
    heap.position.y = 0.1;
    const second = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.2, 7), use('ink'));
    second.position.set(0.3, 0.08, 0.16);
    this.ash.add(heap, second);
    this.eyeballs(this.leftEyes);
    this.shadow = new THREE.Mesh(new THREE.CircleGeometry(0.5, 20), use('shade', 'glow'));
    this.shadow.rotation.x = -Math.PI / 2;
    this.shadow.position.y = 0.03;
    this.group.add(this.ash, this.leftEyes, this.shadow);
    this.group.scale.setScalar(1.18);
  }

  private add(
    on: THREE.Object3D,
    shape: THREE.BufferGeometry,
    material: string,
    [x, y, z]: readonly [number, number, number],
    [sx, sy, sz]: readonly [number, number, number] = [1, 1, 1],
    kind?: Parameters<Materials>[1],
  ) {
    const mesh = new THREE.Mesh(shape, this.use(material, kind));
    mesh.position.set(x, y, z);
    mesh.scale.set(sx, sy, sz);
    on.add(mesh);
    this.flesh.push(mesh);
    return mesh;
  }
  private eyeballs(on: THREE.Object3D) {
    for (const s of [-1, 1]) {
      const at = s * 0.145;
      this.add(on, new THREE.SphereGeometry(0.105, 14, 10), 'eye', [at, 0, 0], [1, 1, 0.8], 'glow');
      this.add(on, new THREE.SphereGeometry(0.043, 9, 7), 'ink', [at * 0.86, -0.01, 0.075]);
    }
  }

  private body() {
    const { j } = this;
    const ball = (r: number) => new THREE.SphereGeometry(r, 14, 11);
    this.add(j.hips, ball(0.24), 'cloth', [0, 0.02, 0], [1.05, 0.8, 0.9]);
    // A ragged skirt.
    for (let i = 0; i < 7; i++) {
      const a = (i / 7) * Math.PI * 2;
      const rag = this.add(j.hips, new THREE.ConeGeometry(0.1, 0.26, 4), 'cloth', [
        0.19 * Math.sin(a),
        -0.12,
        0.16 * Math.cos(a),
      ]);
      rag.rotation.x = Math.PI;
    }
    this.add(j.chest, ball(0.3), 'skin', [0, 0.18, -0.02], [1, 1.12, 0.86]);
    this.add(j.chest, ball(0.24), 'belly', [0, 0.1, 0.09], [0.95, 0.95, 0.85]);
    this.add(
      j.chest,
      new THREE.TorusGeometry(0.25, 0.045, 6, 18),
      'leather',
      [0, -0.05, 0],
    ).rotation.x = Math.PI / 2;
    this.add(j.chest, new THREE.BoxGeometry(0.12, 0.1, 0.05), 'brass', [0, -0.05, 0.26]);

    this.add(j.head, ball(0.36), 'skin', [0, 0.02, 0], [1.08, 0.9, 0.95]);
    this.add(j.head, ball(0.25), 'skin', [0, -0.15, 0.1], [1.05, 0.65, 0.95]);
    this.eyeballs(j.eyes);
    for (const s of [-1, 1] as const) {
      const ear = s < 0 ? j.earL : j.earR;
      for (const [material, width, long, z] of [
        ['skin', 0.16, 0.66, 0],
        ['inner', 0.1, 0.5, 0.035],
      ] as const) {
        const shape = new THREE.ConeGeometry(width, long, 9).translate(0, long / 2, 0);
        const cone = this.add(ear, shape, material, [0, 0, z], [1, 1, 0.32]);
        cone.rotation.z = -s * 1.28;
      }
      this.add(ear, new THREE.TorusGeometry(0.055, 0.014, 5, 12), 'brass', [s * 0.3, -0.03, 0.02]);
      const brow = this.add(j.eyes, new THREE.CapsuleGeometry(0.032, 0.17, 3, 7), 'inner', [
        s * 0.155,
        0.115,
        0.05,
      ]);
      brow.rotation.z = Math.PI / 2 + s * 0.36;
      this.add(j.jaw, new THREE.ConeGeometry(0.026, 0.1, 6), 'tooth', [s * 0.11, 0.03, 0.045]);

      const [arm, fore] = s < 0 ? [j.armL, j.foreL] : [j.armR, j.foreR];
      const [leg, shin] = s < 0 ? [j.legL, j.shinL] : [j.legR, j.shinR];
      this.add(arm, ball(0.1), 'skin', [0, 0, 0]);
      this.add(arm, new THREE.CapsuleGeometry(0.062, 0.2, 4, 8), 'skin', [0, -0.15, 0]);
      this.add(fore, new THREE.CapsuleGeometry(0.056, 0.2, 4, 8), 'skin', [0, -0.13, 0]);
      this.add(fore, new THREE.CylinderGeometry(0.078, 0.07, 0.12, 9), 'leather', [0, -0.17, 0]);
      this.add(fore, ball(0.095), 'skin', [0, -0.29, 0], [1, 1.05, 0.8]);
      for (const i of [-1, 0, 1]) {
        const finger = this.add(fore, new THREE.ConeGeometry(0.03, 0.15, 5), 'skin', [
          i * 0.055,
          -0.4,
          0.02,
        ]);
        finger.rotation.set(Math.PI - 0.25, 0, i * 0.25);
      }
      this.add(leg, new THREE.CapsuleGeometry(0.085, 0.14, 4, 8), 'skin', [0, -0.12, 0]);
      this.add(shin, new THREE.CapsuleGeometry(0.062, 0.14, 4, 8), 'skin', [0, -0.1, 0]);
      this.add(shin, ball(0.1), 'skin', [s * 0.03, -0.215, 0.09], [0.95, 0.5, 1.75]);
      for (const i of [-1, 0, 1])
        this.add(shin, new THREE.ConeGeometry(0.02, 0.07, 5), 'tooth', [
          s * 0.03 + i * 0.05,
          -0.23,
          0.27,
        ]).rotation.x = Math.PI / 2;
    }
    const nose = this.add(j.head, new THREE.ConeGeometry(0.085, 0.36, 9), 'nose', [0, -0.06, 0.46]);
    nose.rotation.x = Math.PI / 2 + 0.42;
    this.add(j.head, ball(0.1), 'nose', [0, -0.02, 0.34]);
    this.add(j.jaw, ball(0.16), 'ink', [0, 0, 0], [1.15, 0.36, 0.4]);
  }

  private skeleton() {
    const { j } = this;
    const bone = (
      on: THREE.Object3D,
      shape: THREE.BufferGeometry,
      at: readonly [number, number, number],
      material = 'bone',
    ) => {
      const mesh = new THREE.Mesh(shape, this.use(material, 'glow'));
      mesh.position.set(...at);
      on.add(mesh);
      this.bones.push(mesh);
      return mesh;
    };
    bone(j.head, new THREE.SphereGeometry(0.29, 14, 10), [0, 0.04, 0]);
    bone(j.head, new THREE.BoxGeometry(0.26, 0.14, 0.2), [0, -0.22, 0.1]);
    for (const s of [-1, 1]) {
      bone(j.head, new THREE.SphereGeometry(0.085, 9, 7), [s * 0.12, 0.05, 0.235], 'hollow');
      bone(j.head, new THREE.BoxGeometry(0.012, 0.09, 0.02), [s * 0.05, -0.22, 0.205], 'hollow');
    }
    bone(j.head, new THREE.ConeGeometry(0.04, 0.08, 3), [0, -0.07, 0.28], 'hollow');
    bone(j.chest, new THREE.CapsuleGeometry(0.032, 0.5, 3, 6), [0, 0.12, 0]);
    for (const [y, r] of [
      [0.32, 0.2],
      [0.21, 0.23],
      [0.1, 0.21],
      [0, 0.16],
    ])
      bone(j.chest, new THREE.TorusGeometry(r, 0.024, 5, 16), [0, y, 0]).rotation.x = Math.PI / 2;
    bone(j.hips, new THREE.BoxGeometry(0.3, 0.09, 0.12), [0, 0, 0]);
    for (const part of [j.armL, j.armR, j.foreL, j.foreR]) {
      bone(part, new THREE.CapsuleGeometry(0.024, 0.2, 3, 6), [0, -0.14, 0]);
      bone(part, new THREE.SphereGeometry(0.045, 7, 6), [0, -0.27, 0]);
    }
    for (const part of [j.legL, j.legR, j.shinL, j.shinR]) {
      bone(part, new THREE.CapsuleGeometry(0.028, 0.15, 3, 6), [0, -0.12, 0]);
      bone(part, new THREE.SphereGeometry(0.048, 7, 6), [0, -0.23, 0]);
    }
  }

  // ── What each one wears ──
  private frozen() {
    const { j } = this;
    const lump = (
      on: THREE.Object3D,
      size: number,
      at: readonly [number, number, number],
      scale: readonly [number, number, number],
    ) => {
      const ice = this.add(on, new THREE.IcosahedronGeometry(size, 0), 'ice', at, scale, 'ice');
      ice.rotation.set(at[0] * 9, at[1] * 7, 0.4);
      this.ice.push(ice);
      return ice;
    };
    lump(j.chest, 0.44, [0, 0.12, 0], [1.05, 1.15, 0.95]);
    lump(j.head, 0.3, [0.04, 0.3, -0.04], [1.25, 0.7, 1.1]);
    lump(j.armL, 0.17, [0, 0.02, 0], [1.1, 1, 1]);
    lump(j.armR, 0.19, [0, 0.02, 0], [1, 1.1, 1]);
    lump(j.foreL, 0.17, [0, -0.28, 0], [1, 1.2, 1]);
    lump(j.shinR, 0.17, [0.02, -0.12, 0.05], [1, 1, 1.2]);
    // Icicles, where a cold goblin has them.
    for (const [on, x, y, z, long] of [
      [j.head, 0, -0.27, 0.6, 0.2],
      [j.earL, -0.35, -0.08, 0, 0.18],
      [j.earR, 0.42, -0.06, 0, 0.24],
      [j.earR, 0.24, -0.1, 0, 0.15],
    ] as const) {
      const icicle = this.add(
        on,
        new THREE.ConeGeometry(0.035, long, 6),
        'ice',
        [x, y - long / 3, z],
        [1, 1, 1],
        'ice',
      );
      icicle.rotation.x = Math.PI;
      this.ice.push(icicle);
    }
    const club = this.add(
      j.foreR,
      new THREE.ConeGeometry(0.09, 0.85, 6),
      'ice',
      [0, -0.3, 0.42],
      [1, 1, 1],
      'ice',
    );
    club.rotation.x = Math.PI / 2;
    this.ice.push(club);
  }
  private flame(on: THREE.Object3D, at: readonly [number, number, number], size: number) {
    for (const [material, k] of [
      ['flame', 1],
      ['spark', 0.55],
    ] as const) {
      const shape = new THREE.ConeGeometry(0.13 * size * k, 0.5 * size * k, 8).translate(
        0,
        0.19 * size * k,
        0,
      );
      this.flames.push(
        this.add(
          on,
          shape,
          material,
          [at[0], at[1], at[2] + 0.2 * size * (1 - k)],
          [1, 1, 1],
          'glow',
        ),
      );
    }
  }
  private burning() {
    const { j } = this;
    for (const [x, y, z, size] of [
      [0, 0.08, 0.05, 1.25],
      [-0.16, 0.03, 0.02, 0.95],
      [0.17, 0.03, 0, 1],
      [-0.05, 0.05, -0.16, 1.1],
      [0.09, 0.07, 0.15, 0.75],
    ])
      this.flame(j.top, [x, y, z], size);
    const stick = this.add(
      j.foreR,
      new THREE.CylinderGeometry(0.035, 0.028, 0.6, 7),
      'wood',
      [0, -0.29, 0.12],
    );
    stick.rotation.x = Math.PI / 2;
    const tip = new THREE.Group();
    tip.position.set(0, -0.29, 0.42);
    tip.rotation.x = Math.PI / 2;
    j.foreR.add(tip);
    this.flame(tip, [0, 0, 0], 0.9);
  }
  private tin() {
    const { j } = this;
    // A cooking pot, a pan on the chest, and a spoon.
    this.add(
      j.top,
      new THREE.CylinderGeometry(0.4, 0.42, 0.34, 16),
      'steel',
      [0, 0.12, -0.02],
      [1, 1, 1],
      'metal',
    );
    this.add(
      j.top,
      new THREE.TorusGeometry(0.42, 0.028, 6, 20),
      'steel',
      [0, -0.05, -0.02],
      [1, 1, 1],
      'metal',
    ).rotation.x = Math.PI / 2;
    for (const s of [-1, 1])
      this.add(j.top, new THREE.TorusGeometry(0.08, 0.02, 5, 10), 'ink', [s * 0.45, 0.14, -0.02]);
    const pan = this.add(
      j.chest,
      new THREE.CylinderGeometry(0.27, 0.23, 0.08, 18),
      'steel',
      [0, 0.17, 0.27],
      [1, 1, 1],
      'metal',
    );
    pan.rotation.x = Math.PI / 2;
    this.add(j.chest, new THREE.TorusGeometry(0.17, 0.012, 5, 18), 'ink', [0, 0.17, 0.315]);
    this.add(
      j.foreR,
      new THREE.CylinderGeometry(0.022, 0.022, 0.6, 6),
      'steel',
      [0, -0.29, 0.2],
      [1, 1, 1],
      'metal',
    ).rotation.x = Math.PI / 2;
    this.add(
      j.foreR,
      new THREE.SphereGeometry(0.12, 10, 8),
      'steel',
      [0, -0.27, 0.56],
      [1, 0.5, 1.3],
      'metal',
    );
  }
  private behindDoor() {
    const { j } = this;
    for (let i = 0; i < 4; i++)
      this.add(j.door, new THREE.BoxGeometry(0.235, 1.02, 0.07), i % 2 ? 'wood' : 'plank', [
        -0.36 + i * 0.24,
        0,
        0,
      ]);
    for (const y of [-0.34, 0.34])
      this.add(j.door, new THREE.BoxGeometry(0.98, 0.09, 0.1), 'iron', [0, y, 0]);
    this.add(j.door, new THREE.SphereGeometry(0.05, 9, 7), 'brass', [0.36, 0, 0.09]);
    // The number of the house he took it from.
    this.add(j.door, new THREE.BoxGeometry(0.05, 0.2, 0.03), 'brass', [-0.06, 0.12, 0.06]);
    this.add(j.door, new THREE.TorusGeometry(0.06, 0.02, 5, 12), 'brass', [0.09, 0.12, 0.06]);
  }

  // ── What they do ──
  pose(quest: Quest, t: number, calm: boolean) {
    const { j, kind } = this;
    for (const [name, at] of Object.entries(JOINTS) as [Joint, readonly number[]][]) {
      j[name].position.set(at[0], at[1], at[2]);
      j[name].rotation.set(0, 0, 0);
      j[name].scale.setScalar(1);
      j[name].visible = true;
    }
    this.group.rotation.set(0, 0, 0);
    this.group.position.x = this.group.position.y = 0;
    this.ash.visible = this.leftEyes.visible = false;
    j.turn.visible = this.shadow.visible = true;
    for (const ice of this.ice) ice.visible = true;
    let xray = false;
    let soot = 0;
    let lit = 1;

    const { phase, spell, loaded } = quest;
    const age = quest.age;
    /** Both sides at once: `side(-1)` is his right hand, on your left. */
    const arms = (up: number, front: number, elbow: number, swing = 0) => {
      j.armL.rotation.set(front + swing, 0, -up);
      j.armR.rotation.set(front - swing, 0, up);
      j.foreL.rotation.x = elbow;
      j.foreR.rotation.x = elbow;
    };
    const legs = (swing: number, bend: number, apart = 0) => {
      j.legL.rotation.set(-swing, 0, -apart);
      j.legR.rotation.set(swing, 0, apart);
      j.shinL.rotation.x = bend * (1 + Math.max(0, swing));
      j.shinR.rotation.x = bend * (1 + Math.max(0, -swing));
    };
    const ears = (up: number, back = 0) => {
      j.earL.rotation.set(0, back, -up);
      j.earR.rotation.set(0, -back, up);
    };
    const mouth = (open: number) => j.jaw.scale.set(1 - 0.25 * open, 1 + 2.4 * open, 1);
    const lift = (y: number) => {
      j.turn.position.y += y;
      this.shadow.scale.setScalar(Math.max(0.4, 1 - 0.5 * y));
    };
    const laugh = (k: number) => {
      const ha = Math.abs(Math.sin(t * 11)) * k;
      j.head.rotation.x -= 0.35 * k;
      mouth(0.35 * k + 0.6 * ha);
      j.chest.rotation.x -= 0.12 * k + 0.05 * ha;
    };

    // Standing or sneaking closer. Everything else is added on top.
    const walks = phase === 'come' && (quest.pace !== null || quest.here < 0.7);
    this.shadow.scale.setScalar(1);
    if (walks) {
      const step = Math.sin(t * 8);
      legs(0.75 * step, 0.45);
      arms(0.45, -0.55, -0.9, 0.5 * step);
      j.turn.position.y += 0.07 * Math.abs(Math.cos(t * 8)) - 0.04;
      j.hips.rotation.y = 0.18 * step;
      j.chest.rotation.set(0.22, -0.3 * step, 0);
      j.head.rotation.set(-0.12, 0.14 * step, 0.08 * step);
      ears(0.12 * Math.abs(Math.cos(t * 8)) - 0.1);
    } else {
      const breath = Math.sin(t * 2.4);
      legs(0, 0.25, 0.14);
      j.legL.rotation.x = j.legR.rotation.x = -0.14;
      arms(0.38 + 0.04 * breath, -0.3, -0.75, 0.08 * Math.sin(t * 1.7));
      j.chest.rotation.set(0.14 + 0.03 * breath, 0.1 * Math.sin(t * 0.9), 0);
      j.head.rotation.set(-0.08, 0.2 * Math.sin(t * 0.8), 0.1 * Math.sin(t * 1.3));
      ears(0.05 * breath, 0.15 * Math.max(0, Math.sin(t * 1.9)) ** 8);
    }
    if (kind === 0) j.turn.position.x += calm ? 0 : 0.008 * Math.sin(t * 38); // He shivers.
    if (kind === 1) j.armR.rotation.x -= 0.5;
    if (kind === 3) {
      // Both hands hold the door, and he looks over it.
      j.armL.rotation.set(-0.95, 0, -0.45);
      j.armR.rotation.set(-0.95, 0, 0.45);
      j.foreL.rotation.x = j.foreR.rotation.x = -0.5;
    }
    j.eyes.scale.y = (t * 0.31) % 1 > 0.965 ? 0.12 : 1;
    if (phase === 'come' && loaded !== null && loaded === kind) {
      // He knows that rune.
      ears(-0.5);
      j.eyes.scale.setScalar(1.12);
      j.head.rotation.x += 0.1;
    } else if (phase === 'come' && !walks && (t * 0.17) % 1 > 0.8) laugh(1);
    if (phase === 'fly') {
      const k = ramp(age, 0.05, 0.25);
      ears(0.55 * k);
      j.eyes.scale.setScalar(1 + 0.22 * k);
      mouth(0.7 * k);
      j.chest.rotation.x -= 0.25 * k;
    }

    if (phase === 'react' && spell !== null) {
      const k = within(age / LASTS.react);
      const on = Math.min(1, 5 * k) * (1 - ramp(k, 0.55, 0.75));
      const quick = Math.sin(age * 16);
      if (spell === 0) {
        lift(0.2 * Math.abs(quick) * on);
        arms(0.5 + 1.7 * on, 0, -0.4 * on, 0.4 * quick * on);
        legs(0.8 * quick * on, 0.4);
        soot = 0.55 * on;
        mouth(0.8 * on);
      } else if (spell === 1) {
        const wet = 1 - ramp(k, 0.2, 0.3);
        const shakes = ramp(k, 0.25, 0.35) * (1 - ramp(k, 0.55, 0.7));
        j.turn.position.z -= 0.35 * wet * Math.min(1, 8 * k);
        j.chest.rotation.x -= 0.4 * wet;
        j.eyes.scale.y = wet + shakes > 0.3 ? 0.12 : 1;
        j.head.rotation.y = 0.7 * Math.sin(age * 26) * shakes;
        j.chest.rotation.y = -0.4 * Math.sin(age * 26) * shakes;
        ears(0.4 * Math.cos(age * 26) * shakes - 0.4 * wet);
        if (kind === 1) lit = 1 - 0.8 * (1 - ramp(k, 0.35, 0.7));
      } else if (spell === 2) {
        const buzz = Math.sin(age * 55) * on * (calm ? 0 : 1);
        arms(0.4 + 0.9 * on, 0, 0);
        legs(0, 0.1, 0.35 * on);
        ears(0.7 * on);
        j.turn.position.x += 0.035 * buzz;
        j.eyes.scale.setScalar(1 + 0.3 * on);
        mouth(0.3 * on);
      } else {
        const hop = Math.sin(Math.PI * ramp(k, 0.12, 0.55));
        lift(0.95 * hop);
        legs(0, 0.25 + 1.6 * hop, 0.2);
        j.legL.rotation.x = j.legR.rotation.x = -1.2 * hop;
        arms(0.4 + 1.6 * hop, 0, -0.3);
        ears(0.5 * hop);
        mouth(0.8 * hop);
      }
      if (k > 0.68) laugh(1);
    }

    if (phase === 'gone') {
      if (kind === 0) {
        // The ice bursts, he runs on the spot in flames, and he falls into a heap of ash.
        for (const ice of this.ice) ice.visible = age < 0.06;
        const quick = Math.sin(age * 21);
        soot = ramp(age, 0.15, 1.3);
        lift(0.24 * Math.abs(quick) * (1 - ramp(age, 1.4, 1.6)));
        arms(2.3 + 0.35 * quick, 0, -0.3, 0.5 * quick);
        legs(1.1 * quick, 0.6);
        j.turn.rotation.y = 0.5 * Math.sin(age * 7);
        j.head.rotation.x = -0.3;
        ears(0.5 + 0.3 * quick);
        mouth(1);
        j.eyes.scale.setScalar(1.25);
        const down = ramp(age, 1.6, 2);
        j.turn.scale.set(1 - 0.35 * down, 1 - 0.98 * down * down, 1 - 0.35 * down);
        j.turn.position.y -= 0.8 * down * down;
        j.eyes.visible = down === 0;
        this.leftEyes.visible = down > 0;
        // They stay in the air for a moment.
        const drop = ramp(age, 2, 2.3);
        const bounce = 0.12 * Math.abs(Math.sin(Math.PI * ramp(age, 2.3, 2.5)));
        this.leftEyes.position.set(0, 1.42 - 1.13 * drop * drop + bounce, 0.36);
        const shut = (age > 2.55 && age < 2.65) || (age > 2.75 && age < 2.83);
        this.leftEyes.scale.set(1.2, shut ? 0.1 : 1.2, 1.2);
        j.turn.visible = down < 1;
        this.ash.visible = down > 0.3;
        this.ash.scale.setScalar(Math.max(0.01, ramp(down, 0.3, 1)));
      } else if (kind === 1) {
        // The wave takes him away, over and over.
        const far = age ** 1.55;
        lit = 0;
        j.turn.position.z -= 5.2 * far;
        lift(0.35 * Math.min(1, 4 * age) + 0.16 * Math.sin(age * 6));
        j.turn.rotation.set(-0.9 * age, 0.6 * Math.sin(age * 3), -3.6 * age);
        arms(1.9 + 0.7 * Math.sin(age * 13), 0, -0.3, 0.5 * Math.sin(age * 17));
        legs(1.1 * Math.sin(age * 15), 0.7);
        j.eyes.scale.setScalar(1.25);
        mouth(0.9);
        this.shadow.visible = false;
      } else if (kind === 2) {
        // He lights up, stands there black for a moment, and falls over like a plank.
        const on = 1 - ramp(age, 1.15, 1.25);
        const buzz = calm ? 0 : Math.sin(age * 60) * on;
        xray = calm
          ? age > 0.2 && age < 1.1
          : (age > 0.12 && age < 0.45) || (age > 0.72 && age < 1.08);
        soot = ramp(age, 0.5, 1.1);
        lift(0.22 * on);
        arms(1.25 + 0.06 * buzz, 0, 0);
        legs(0, 0.05, 0.4);
        ears(0.75);
        j.turn.position.x += 0.03 * buzz;
        j.head.rotation.set(-0.2 * on, 0, 0);
        j.eyes.scale.setScalar(1.3 - 0.2 * ramp(age, 1.2, 1.4));
        if (age > 1.45 && age < 1.55) j.eyes.scale.y = 0.1;
        mouth(on);
        const fall = ramp(age, 1.75, 2.15) ** 2;
        const bounce = 0.09 * Math.sin(Math.PI * ramp(age, 2.15, 2.35));
        this.group.rotation.x = -(Math.PI / 2) * fall + bounce;
        this.group.position.y = 0.2 * fall;
        this.shadow.visible = fall === 0;
        if (fall === 1) j.eyes.scale.y = 0.12;
        // The pot goes up, and comes down later than he does.
        const up = ramp(age, 0.1, 2.45);
        const high = 4 * up * (1 - up);
        j.top.position.y += 1.5 * high * (1 - fall);
        j.top.position.z += 1.6 * high * fall;
        j.top.rotation.y = 9 * up;
        j.top.rotation.x = 0.5 * Math.sin(7 * up) * high;
      } else {
        // The floor opens. He needs a second to notice.
        const drop = ramp(age, 0.35, 0.8);
        const fall = ramp(age, 1.35, 1.8);
        j.door.position.y -= 3.4 * drop * drop;
        j.door.rotation.set(0.5 * drop, 0, 0.5 * drop);
        j.door.visible = drop < 1;
        const run = Math.sin(age * 24) * ramp(age, 0.4, 0.55) * (1 - ramp(age, 0.85, 0.95));
        legs(1.1 * run, 0.5);
        arms(0.5 + 0.2 * drop, -0.4, -0.6, 0.6 * run);
        const looks = ramp(age, 0.8, 0.9) * (1 - ramp(age, 1.08, 1.16));
        j.head.rotation.set(0.75 * looks, 0, 0);
        ears(-0.55 * ramp(age, 0.85, 1.1) + 1.3 * fall);
        j.eyes.scale.setScalar(1 + 0.3 * ramp(age, 0.95, 1.15));
        mouth(0.25 + 0.75 * fall);
        lift(0.06 * drop);
        if (fall > 0) {
          arms(2.7, 0, 0);
          j.turn.position.y -= 3.6 * fall * fall;
          j.turn.scale.set(0.9, 1 + 0.25 * fall, 0.9);
        }
        this.shadow.visible = false;
        j.turn.visible = fall < 1;
      }
    }

    for (const part of this.flesh) part.visible = !xray;
    for (const part of this.bones) part.visible = xray;
    if (kind === 0) for (const ice of this.ice) ice.visible &&= phase !== 'gone' || age < 0.06;
    this.flames.forEach((f, i) => {
      f.visible = lit > 0.05 && !xray;
      f.scale.set(
        lit,
        lit * (1 + 0.22 * Math.sin(t * 15 + i * 1.9) + 0.12 * Math.sin(t * 27 + i)),
        lit,
      );
      f.rotation.z = 0.14 * Math.sin(t * 9 + i * 2.3);
    });
    return { soot };
  }
}
