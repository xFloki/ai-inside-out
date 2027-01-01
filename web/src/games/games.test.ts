import * as THREE from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { hash } from './hash';
import { KEEPER_HEIGHTS, Keeper, type Kind } from './keeper';
import type { Palette } from './palette';
import { CampFire } from './scenery';
import { hasWebGL, stageHeight, startLoop } from './stage';
import { World } from './world';

// Node has no WebGL. Everything else of three works without it.
vi.mock('three', async (original) => ({
  ...(await original<typeof THREE>()),
  WebGLRenderer: class {
    shadowMap = {};
    setPixelRatio = vi.fn();
    setSize = vi.fn();
    render = vi.fn();
    dispose = vi.fn();
  },
}));
afterEach(() => vi.unstubAllGlobals());

describe('the height of a stage', () => {
  const height = (width: number) => stageHeight(width, [0.5, 1], [300, 460]);
  it('is a share of the width, and a larger one on a phone', () => {
    expect(height(700)).toBe(350);
    expect(height(390)).toBe(390);
  });
  it('stays between its limits', () => {
    expect(height(540)).toBe(300);
    expect(height(1100)).toBe(460);
  });
});

describe('the loop', () => {
  it('counts time while nobody looks, and gives the game at most a tenth of a second', () => {
    let tick: (now: number) => void = () => {};
    const cancel = vi.fn();
    vi.stubGlobal('requestAnimationFrame', (f: typeof tick) => ((tick = f), 7));
    vi.stubGlobal('cancelAnimationFrame', cancel);
    let seen = true;
    const frames: [number, number][] = [];
    const stop = startLoop(
      () => seen,
      (dt, t) => frames.push([dt, t]),
    );
    tick(5000);
    tick(5020);
    seen = false;
    tick(5040);
    seen = true;
    tick(5050);
    tick(9000);
    expect(frames.map(([dt, t]) => [+dt.toFixed(6), t])).toEqual([
      [0.1, 5],
      [0.02, 5.02],
      [0.01, 5.05],
      [0.1, 9],
    ]);
    stop();
    expect(cancel).toHaveBeenCalledWith(7);
  });
});

it('a browser that throws has no WebGL', () => {
  const element = (getContext: () => unknown) =>
    vi.stubGlobal('document', { createElement: () => ({ getContext }) });
  element(() => null);
  expect(hasWebGL()).toBe(false);
  element(() => {
    throw new Error('blocked');
  });
  expect(hasWebGL()).toBe(false);
  element(() => ({}));
  expect(hasWebGL()).toBe(true);
});

it('hash gives the same number in [0, 1) every time', () => {
  const many = Array.from({ length: 500 }, (_, i) => hash(i));
  expect(many.every((v) => v >= 0 && v < 1)).toBe(true);
  expect(new Set(many).size).toBe(500);
  expect(many.map((_, i) => hash(i))).toEqual(many);
});

const colors = { dark: 'black', rock: 'gray', dim: 'silver', light: 'white', token: 'gold' };
const palette = { ...colors, panel: 'navy' } as Palette;

describe('a world', () => {
  class Hut extends World {
    steps: string[] = [];
    wall!: THREE.Mesh;
    constructor() {
      const fov = (aspect: number) => (aspect < 1 ? 60 : 40);
      super({} as HTMLCanvasElement, { fov, far: 50, exposure: 1 });
    }
    protected build() {
      this.steps.push('build');
      this.wall = new THREE.Mesh(new THREE.BoxGeometry(), this.solid('wall'));
      this.scene.add(this.wall);
    }
    protected paint(p: Palette) {
      this.steps.push(`paint ${p.light}`);
      this.solid('wall').color.set(p.light);
    }
    at = (x: number, y: number, z: number) => this.spot(x, y, z);
    get angle() {
      return this.camera.fov;
    }
  }

  it('is built once and painted again for each theme', () => {
    const hut = new Hut();
    hut.open(palette);
    hut.setPalette({ ...palette, light: 'black' });
    expect(hut.steps).toEqual(['build', 'paint white', 'paint black']);
    expect((hut.wall.material as THREE.MeshStandardMaterial).color.getHex()).toBe(0);
  });
  it('fits its camera to the canvas and finds points on it', () => {
    const hut = new Hut();
    hut.resize(300, 600, 3);
    expect(hut.angle).toBe(60);
    hut.resize(800, 400, 3);
    expect(hut.angle).toBe(40);
    const middle = hut.at(0, 0, -5);
    expect(middle.x).toBeCloseTo(400);
    expect(middle.y).toBeCloseTo(200);
    expect(hut.at(1, 1, -5).y).toBeLessThan(200);
  });
  it('frees what it made', () => {
    const hut = new Hut();
    hut.open(palette);
    const freed: string[] = [];
    hut.wall.geometry.addEventListener('dispose', () => freed.push('geometry'));
    (hut.wall.material as THREE.Material).addEventListener('dispose', () => freed.push('material'));
    hut.dispose();
    expect(new Set(freed)).toEqual(new Set(['geometry', 'material']));
  });
});

describe('scenery is a function of time', () => {
  /** Where everything stands, as numbers. */
  const standing = (root: THREE.Object3D) => {
    root.updateMatrixWorld(true);
    const out: number[] = [];
    root.traverse((o) => {
      out.push(...o.matrixWorld.elements);
      if (o instanceof THREE.PointLight) out.push(o.intensity);
    });
    return out;
  };
  it('the fire burns the same at the same time, whatever came before', () => {
    const plain = new THREE.MeshBasicMaterial();
    const fire = new CampFire(plain, plain);
    fire.burn(3.2);
    const before = standing(fire.group);
    fire.burn(8);
    expect(standing(fire.group)).not.toEqual(before);
    fire.burn(3.2);
    expect(standing(fire.group)).toEqual(before);
  });
  it.each([0, 1, 2, 3] as Kind[])('keeper %i is as tall as it says, and jumps', (kind) => {
    const plain = new THREE.MeshBasicMaterial();
    const keeper = new Keeper(kind, { cloak: plain, trim: plain, face: plain, eye: plain });
    const top = () => new THREE.Box3().setFromObject(keeper.group).max.y;
    expect(Math.abs(top() - KEEPER_HEIGHTS[kind])).toBeLessThan(0.15);
    keeper.pose(2, 0, kind);
    const rest = standing(keeper.group);
    const low = top();
    keeper.pose(2, 0.5, kind);
    expect(top()).toBeGreaterThan(low + 0.4);
    keeper.pose(2, 1, kind);
    standing(keeper.group).forEach((v, i) => expect(v).toBeCloseTo(rest[i], 9));
  });
});
