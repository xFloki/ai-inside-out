/**
 * The road at dusk in Three.js: a meadow, a few pines, sheep, and low cars seen from behind.
 *
 * `Scene3D.draw(state)` renders one frame. What it shows depends on `state` and on where the
 * camera was, which follows the car softly. This file is the only one here that imports three,
 * and the stage loads it with a dynamic import.
 */
import * as THREE from 'three';
import { BEAMS, HALF, REACH, ROAD, startOf, type Car } from './track';
import type { Sheep } from './game';
import { random } from './learner';

export interface CarState {
  car: Car;
  /** `you`: driven by a person now. `ghost`: driven by weights. `rival`: the second ghost. */
  look: 'you' | 'ghost' | 'rival';
  key: 0 | 1 | 2;
}
export interface SceneState {
  /** Seconds, for grass, sheep and stars. */
  t: number;
  /** Seconds since the last frame, for the camera. */
  dt: number;
  cars: CarState[];
  /** Which of `cars` the camera follows. */
  follow: number;
  sheep: readonly Sheep[];
  /** The sheep that was just bumped, which jumps. */
  startled: Sheep | null;
  /** The five beams of the followed car, 0 to 1, or null. */
  beams: readonly number[] | null;
  /** Put the camera in place at once instead of moving it there. */
  cut: boolean;
}
export interface Palette {
  sky: string;
  dark: string;
  edge: string;
  light: string;
  dim: string;
  you: string;
  ghost: string;
  rival: string;
  beam: string;
}

const UP = 0.02;
const mixed = (a: string, b: string, t: number) =>
  new THREE.Color().setStyle(a).lerp(new THREE.Color().setStyle(b), t);

/** A flat band along the road between two distances from its middle. */
function band(from: number, to: number, y: number, dash = 0): THREE.BufferGeometry {
  const { middle } = ROAD;
  const n = middle.length;
  const positions: number[] = [];
  const index: number[] = [];
  for (let i = 0; i <= n; i++)
    for (const side of [from, to]) {
      const p = startOf(ROAD, side, i % n);
      positions.push(p.x, y, -p.y);
    }
  for (let i = 0; i < n; i++) {
    if (dash && i % (2 * dash) >= dash) continue;
    const a = 2 * i;
    index.push(a, a + 2, a + 1, a + 1, a + 2, a + 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

interface CarModel {
  group: THREE.Group;
  body: THREE.MeshStandardMaterial;
  front: THREE.Object3D[];
  lamps: THREE.MeshBasicMaterial;
}

export class Scene3D {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(58, 1, 0.1, 260);
  private materials: Record<string, THREE.MeshStandardMaterial | THREE.MeshBasicMaterial> = {};
  private cars: Partial<Record<CarState['look'], CarModel>> = {};
  private flock = new THREE.Group();
  private flockOf: readonly Sheep[] | null = null;
  private beams: THREE.Mesh[] = [];
  private headlight = new THREE.SpotLight();
  private hemi = new THREE.HemisphereLight();
  private moon = new THREE.DirectionalLight();
  private stars!: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private dome!: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private flies!: THREE.Points<THREE.BufferGeometry, THREE.PointsMaterial>;
  private heading = 0;
  private spot = new THREE.Vector3();
  private lean = 0;

  constructor(canvas: HTMLCanvasElement, palette: Palette) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.25;
    this.scene.fog = new THREE.Fog(0, 26, 105);
    this.build();
    this.setPalette(palette);
  }

  private solid(name: string): THREE.MeshStandardMaterial {
    this.materials[name] ??= new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true });
    return this.materials[name] as THREE.MeshStandardMaterial;
  }
  private flat(name: string): THREE.MeshBasicMaterial {
    this.materials[name] ??= new THREE.MeshBasicMaterial();
    return this.materials[name] as THREE.MeshBasicMaterial;
  }

  private build() {
    const { scene } = this;
    const next = random(11);
    const ground = new THREE.Mesh(new THREE.CircleGeometry(240, 40), this.solid('grass'));
    ground.rotation.x = -Math.PI / 2;
    scene.add(ground);

    const road = this.solid('road');
    road.side = THREE.DoubleSide;
    const paint = this.solid('paint');
    paint.side = THREE.DoubleSide;
    scene.add(
      new THREE.Mesh(band(-HALF, HALF, UP), road),
      new THREE.Mesh(band(HALF - 0.28, HALF, UP * 2), paint),
      new THREE.Mesh(band(-HALF, 0.28 - HALF, UP * 2), paint),
      new THREE.Mesh(band(-0.07, 0.07, UP * 2, 3), paint),
    );
    // The start line, two rows of squares.
    for (let row = 0; row < 2; row++)
      for (let i = 0; i < 12; i++) {
        if ((i + row) % 2) continue;
        const width = (2 * HALF - 0.6) / 12;
        const tile = new THREE.Mesh(new THREE.PlaneGeometry(0.7, width), paint);
        const p = startOf(ROAD, -HALF + 0.3 + width * (i + 0.5), 1);
        tile.rotation.set(-Math.PI / 2, 0, p.heading);
        tile.position.set(p.x + Math.cos(p.heading) * 0.7 * row, UP * 3, -p.y);
        scene.add(tile);
      }

    // Pines, stones and tufts, kept off the road.
    const spots = (count: number, clear: number, spread: number) => {
      const out: [number, number][] = [];
      while (out.length < count) {
        const x = (next() - 0.5) * 2 * spread;
        const y = (next() - 0.5) * 1.5 * spread;
        if (ROAD.middle.every(([mx, my]) => Math.hypot(mx - x, my - y) > HALF + clear))
          out.push([x, y]);
      }
      return out;
    };
    const place = (
      geometry: THREE.BufferGeometry,
      name: string,
      at: [number, number][],
      height: number,
      size: () => number,
    ) => {
      const mesh = new THREE.InstancedMesh(geometry, this.solid(name), at.length);
      const matrix = new THREE.Matrix4();
      const turn = new THREE.Quaternion();
      at.forEach(([x, y], i) => {
        const s = size();
        turn.setFromAxisAngle(new THREE.Vector3(0, 1, 0), next() * 6);
        matrix.compose(new THREE.Vector3(x, height * s, -y), turn, new THREE.Vector3(s, s, s));
        mesh.setMatrixAt(i, matrix);
      });
      scene.add(mesh);
      return mesh;
    };
    const trees = spots(120, 2.4, 82);
    const sizes = trees.map(() => 0.75 + next() * 0.9);
    let turn = 0;
    const size = () => sizes[turn++ % sizes.length];
    place(new THREE.CylinderGeometry(0.16, 0.22, 1, 5), 'trunk', trees, 0.5, size);
    place(new THREE.ConeGeometry(1.35, 2.2, 7), 'pine', trees, 1.8, size);
    place(new THREE.ConeGeometry(1.0, 1.8, 7), 'pine', trees, 2.9, size);
    place(new THREE.ConeGeometry(0.62, 1.3, 7), 'pine', trees, 3.9, size);
    place(
      new THREE.DodecahedronGeometry(0.4, 0),
      'stone',
      spots(70, 0.8, 70),
      0.4,
      () => 0.4 + next(),
    );
    place(
      new THREE.ConeGeometry(0.09, 0.5, 3),
      'tuft',
      spots(900, 0.3, 64),
      0.25,
      () => 0.6 + next() * 0.7,
    );
    // Hills on the horizon.
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2;
      const hill = new THREE.Mesh(
        new THREE.ConeGeometry(20 + next() * 16, 10 + next() * 15, 6),
        this.solid('hill'),
      );
      hill.position.set(Math.cos(a) * (112 + next() * 20), 0, Math.sin(a) * (112 + next() * 20));
      hill.rotation.y = next() * 3;
      scene.add(hill);
    }

    // The sky: the last light along the horizon, darker further up.
    const dome = new THREE.SphereGeometry(236, 24, 16);
    this.dome = new THREE.Mesh(
      dome,
      new THREE.MeshBasicMaterial({ side: THREE.BackSide, vertexColors: true, fog: false }),
    );
    scene.add(this.dome);

    const sky: number[] = [];
    for (let i = 0; i < 260; i++) {
      const a = next() * Math.PI * 2;
      const up = 0.12 + next() * 1.1;
      sky.push(
        Math.cos(a) * Math.cos(up) * 230,
        Math.sin(up) * 230,
        Math.sin(a) * Math.cos(up) * 230,
      );
    }
    const stars = new THREE.BufferGeometry();
    stars.setAttribute('position', new THREE.Float32BufferAttribute(sky, 3));
    this.stars = new THREE.Points(
      stars,
      new THREE.PointsMaterial({ size: 1.7, sizeAttenuation: false, fog: false }),
    );
    scene.add(this.stars);

    const glow: number[] = [];
    for (const [x, y] of spots(150, 0.5, 62)) glow.push(x, 0.5 + next() * 1.4, -y);
    const flies = new THREE.BufferGeometry();
    flies.setAttribute('position', new THREE.Float32BufferAttribute(glow, 3));
    this.flies = new THREE.Points(flies, new THREE.PointsMaterial({ size: 0.13 }));
    scene.add(this.flies);

    for (let i = 0; i < BEAMS.length; i++) {
      const beam = new THREE.Mesh(new THREE.PlaneGeometry(1, 0.07), this.flat('beam'));
      const end = new THREE.Mesh(new THREE.CircleGeometry(0.24, 14), this.flat('beam'));
      beam.rotation.order = end.rotation.order = 'YXZ';
      end.name = 'end';
      this.beams.push(beam, end);
      scene.add(beam, end);
    }
    this.flat('beam').side = THREE.DoubleSide;

    this.hemi.intensity = 1.5;
    this.moon.intensity = 1.6;
    this.moon.position.set(-40, 60, 25);
    this.headlight.angle = 0.6;
    this.headlight.penumbra = 0.7;
    this.headlight.distance = 34;
    this.headlight.decay = 1.1;
    this.headlight.intensity = 60;
    scene.add(this.hemi, this.moon, this.headlight, this.headlight.target, this.flock);
  }

  private carModel(look: CarState['look']): CarModel {
    const known = this.cars[look];
    if (known) return known;
    const group = new THREE.Group();
    const body = this.solid(`car-${look}`);
    const dark = this.solid('tire');
    const add = (g: THREE.BufferGeometry, x: number, y: number, z: number, m: THREE.Material) => {
      const mesh = new THREE.Mesh(g, m);
      mesh.position.set(x, y, z);
      group.add(mesh);
      return mesh;
    };
    add(new THREE.BoxGeometry(2.1, 0.34, 1.02), 0, 0.42, 0, body);
    add(new THREE.BoxGeometry(0.62, 0.2, 0.86), 0.98, 0.36, 0, body);
    add(new THREE.CylinderGeometry(0.42, 0.62, 0.42, 6), -0.18, 0.76, 0, this.solid('glass'));
    add(new THREE.BoxGeometry(0.26, 0.08, 1.16), -1.0, 0.86, 0, body);
    for (const z of [-0.4, 0.4]) add(new THREE.BoxGeometry(0.08, 0.34, 0.06), -0.98, 0.7, z, dark);
    const lamps = this.flat(`lamp-${look}`);
    for (const z of [-0.34, 0.34])
      add(new THREE.BoxGeometry(0.04, 0.1, 0.26), -1.06, 0.47, z, lamps);
    for (const z of [-0.3, 0.3])
      add(new THREE.BoxGeometry(0.05, 0.08, 0.2), 1.3, 0.38, z, this.flat('white'));
    const front: THREE.Object3D[] = [];
    for (const x of [-0.68, 0.72])
      for (const z of [-0.6, 0.6]) {
        const wheel = add(new THREE.CylinderGeometry(0.3, 0.3, 0.26, 10), x, 0.3, z, dark);
        wheel.rotation.x = Math.PI / 2;
        if (x > 0) {
          wheel.rotation.order = 'YXZ';
          front.push(wheel);
        }
      }
    if (look !== 'you') {
      body.transparent = true;
      body.opacity = 0.82;
    }
    this.scene.add(group);
    return (this.cars[look] = { group, body, front, lamps });
  }

  private sheepModel(s: Sheep, seed: number): THREE.Group {
    const next = random(seed + 40);
    const group = new THREE.Group();
    const wool = this.solid('wool');
    const face = this.solid('face');
    const add = (g: THREE.BufferGeometry, x: number, y: number, z: number, m: THREE.Material) => {
      const mesh = new THREE.Mesh(g, m);
      mesh.position.set(x, y, z);
      group.add(mesh);
      return mesh;
    };
    add(new THREE.IcosahedronGeometry(0.62, 1), 0, 0.88, 0, wool).scale.set(1.25, 0.95, 0.95);
    for (let i = 0; i < 9; i++) {
      const a = next() * 6.3;
      add(
        new THREE.IcosahedronGeometry(0.24 + next() * 0.1, 0),
        Math.cos(a) * 0.55,
        0.85 + next() * 0.45,
        Math.sin(a) * 0.42,
        wool,
      );
    }
    add(new THREE.BoxGeometry(0.42, 0.36, 0.32), 0.88, 1.12, 0, face).name = 'head';
    add(new THREE.IcosahedronGeometry(0.2, 0), 0.76, 1.36, 0, wool);
    for (const z of [-0.25, 0.25])
      add(new THREE.BoxGeometry(0.1, 0.1, 0.24), 0.78, 1.2, z * 1.05, face);
    for (const z of [-0.09, 0.09])
      add(new THREE.BoxGeometry(0.03, 0.09, 0.07), 1.1, 1.18, z, this.flat('white'));
    for (const x of [-0.42, 0.42])
      for (const z of [-0.26, 0.26])
        add(new THREE.CylinderGeometry(0.07, 0.06, 0.5, 5), x, 0.25, z, face);
    group.position.set(s.x, 0, -s.y);
    group.rotation.y = next() * 6.3;
    group.userData.rest = group.rotation.y;
    return group;
  }

  setPalette(p: Palette) {
    const set = (name: string, color: THREE.Color) => this.materials[name]?.color.copy(color);
    const horizon = mixed(p.dim, p.you, 0.3).lerp(new THREE.Color().setStyle(p.sky), 0.35);
    const above = mixed(p.sky, p.beam, 0.05);
    (this.scene.fog as THREE.Fog).color.copy(horizon);
    const at = this.dome.geometry.getAttribute('position');
    const colors: number[] = [];
    for (let i = 0; i < at.count; i++) {
      const up = Math.min(1, Math.max(0, at.getY(i) / 95));
      const c = horizon.clone().lerp(above, Math.sqrt(up));
      colors.push(c.r, c.g, c.b);
    }
    this.dome.geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
    this.flies.material.color.copy(mixed(p.you, p.light, 0.3));
    for (const look of ['you', 'ghost', 'rival'] as const) {
      this.carModel(look);
      set(`car-${look}`, mixed(p[look], p.light, 0.08));
      set(`lamp-${look}`, mixed(p[look], p.light, 0.35));
      const { body } = this.cars[look]!;
      body.emissive.copy(mixed(p[look], p.dark, 0.4));
      body.emissiveIntensity = 0.55;
    }
    this.sheepModel({ x: 0, y: 0, index: 0, side: 0 }, 0); // makes its materials
    const green = new THREE.Color().setStyle(p.ghost);
    set('grass', mixed(p.edge, p.dim, 0.15).lerp(green, 0.1));
    set('road', mixed(p.dark, p.edge, 0.25));
    set('paint', mixed(p.light, p.dim, 0.25));
    set('trunk', mixed(p.dark, p.dim, 0.4));
    set('pine', mixed(p.edge, p.dim, 0.3).lerp(green, 0.13));
    set('tuft', mixed(p.edge, p.dim, 0.55).lerp(green, 0.2));
    set('stone', mixed(p.dim, p.light, 0.1));
    set('hill', mixed(p.edge, p.sky, 0.35));
    set('tire', mixed(p.dark, p.sky, 0.5));
    set('glass', mixed(p.dark, p.edge, 0.6));
    set('wool', mixed(p.light, p.dim, 0.05));
    set('face', mixed(p.dark, p.edge, 0.3));
    set('white', mixed(p.light, p.dim, 0));
    set('beam', mixed(p.beam, p.beam, 0));
    this.stars.material.color.copy(mixed(p.light, p.dim, 0.4));
    this.hemi.color.setStyle(p.light);
    this.hemi.groundColor.setStyle(p.edge);
    this.moon.color.setStyle(p.light);
    this.headlight.color.setStyle(p.light);
  }

  resize(width: number, height: number, ratio: number) {
    this.renderer.setPixelRatio(Math.min(2, ratio));
    this.renderer.setSize(Math.max(1, width), Math.max(1, height), false);
    this.camera.aspect = width / height;
    this.camera.fov = this.camera.aspect < 1.2 ? 68 : 58;
    this.camera.updateProjectionMatrix();
  }

  draw(state: SceneState) {
    const { t, dt } = state;
    for (const model of Object.values(this.cars)) model.group.visible = false;
    for (const { car, look, key } of state.cars) {
      const { group, front } = this.carModel(look);
      group.visible = true;
      group.position.set(car.x, 0.02 * Math.abs(Math.sin(t * 17)), -car.y);
      group.rotation.set(-car.turning * 0.05, car.heading, 0);
      for (const wheel of front) wheel.rotation.y = (1 - key) * 0.3 * 0.5 + car.turning * 0.12;
    }

    if (this.flockOf !== state.sheep) {
      this.flock.clear();
      state.sheep.forEach((s, i) => this.flock.add(this.sheepModel(s, i)));
      this.flockOf = state.sheep;
    }
    const lead = state.cars[state.follow]?.car;
    if (!lead) return;
    state.sheep.forEach((s, i) => {
      const model = this.flock.children[i] as THREE.Group;
      const far = Math.hypot(s.x - lead.x, s.y - lead.y);
      const jump = s === state.startled ? Math.abs(Math.sin(t * 9)) * 0.8 : 0;
      model.position.y = jump;
      const head = model.getObjectByName('head')!;
      // It looks up when a car comes, and chews the rest of the time.
      const toward = Math.atan2(lead.y - s.y, lead.x - s.x) - (model.userData.rest as number);
      const turn = Math.atan2(Math.sin(toward), Math.cos(toward));
      const goal = far < 20 ? Math.max(-0.9, Math.min(0.9, turn)) : 0.2 * Math.sin(t * 0.7 + i);
      head.rotation.y += (goal - head.rotation.y) * Math.min(1, dt * 5);
      head.rotation.z = far < 20 ? 0 : 0.12 * Math.sin(t * 5 + i * 2);
    });

    const beams = state.beams;
    this.beams.forEach((mesh, k) => {
      const i = k >> 1;
      mesh.visible = beams !== null && beams[i] > 0.02;
      if (!beams || !mesh.visible) return;
      const angle = lead.heading + BEAMS[i];
      const far = beams[i] * REACH;
      const from = mesh.name === 'end' ? far : far / 2 + 0.6;
      mesh.position.set(
        lead.x + Math.cos(angle) * from,
        UP * 5,
        -(lead.y + Math.sin(angle) * from),
      );
      mesh.rotation.set(-Math.PI / 2, angle, 0);
      if (mesh.name !== 'end') mesh.scale.x = Math.max(0.01, far - 1.2);
    });

    // The camera sits behind and above the car and turns with it, a little late.
    const soft = state.cut ? 1 : 1 - Math.exp(-dt * 4.5);
    const turn = lead.heading - this.heading;
    this.heading += Math.atan2(Math.sin(turn), Math.cos(turn)) * soft;
    this.lean += (lead.turning - this.lean) * (state.cut ? 1 : 1 - Math.exp(-dt * 3));
    this.spot.set(lead.x, 0, -lead.y);
    const [c, s] = [Math.cos(this.heading), Math.sin(this.heading)];
    this.camera.position.set(this.spot.x - c * 7.4, 4.3, this.spot.z + s * 7.4);
    this.camera.lookAt(this.spot.x + c * 5, 0.7, this.spot.z - s * 5);
    this.camera.rotateZ(this.lean * 0.02);
    this.stars.position.set(this.spot.x, 0, this.spot.z);
    this.dome.position.copy(this.stars.position);
    this.flies.position.y = 0.25 * Math.sin(t * 0.8);
    this.flies.position.x = 0.3 * Math.sin(t * 0.5);

    const [hc, hs] = [Math.cos(lead.heading), Math.sin(lead.heading)];
    this.headlight.position.set(lead.x - hc * 0.5, 2.2, -lead.y + hs * 0.5);
    this.headlight.target.position.set(lead.x + hc * 12, 0, -lead.y - hs * 12);
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.scene.traverse((object) => {
      if (object instanceof THREE.Mesh || object instanceof THREE.Points) object.geometry.dispose();
    });
    for (const material of Object.values(this.materials)) material.dispose();
    for (const thing of [this.stars, this.flies, this.dome]) thing.material.dispose();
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
