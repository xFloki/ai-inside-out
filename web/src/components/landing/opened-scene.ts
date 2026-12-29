/**
 * The model opened up: seven plates in a row, one per kind of thing the course explains.
 *
 * `OpenedScene.draw(state)` renders one frame and returns where each plate landed on screen, so the
 * component can put real buttons on top. The picture depends only on `state`: no clock and no
 * random numbers. This file is the only one on the landing page that imports three, and the
 * component loads it with a dynamic import after the page is up.
 */
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export const PLATES = ['token', 'vector', 'attention', 'param', 'prob', 'grad', 'tool'] as const;
export type PlateKind = (typeof PLATES)[number];

export interface OpenedData {
  tokens: readonly string[];
  /** Weights from the token at `source` to every token of the sentence. */
  attention: readonly number[];
  source: number;
  next: readonly { token: string; prob: number }[];
  /** First numbers of each token's vector: (tokens, dims). */
  vectors: readonly (readonly number[])[];
  /** A corner of a weight matrix: (inputs, outputs). */
  weights: readonly (readonly number[])[];
  /** Points and the downhill path of the linear regression lesson. */
  loss: { points: readonly (readonly number[])[]; w: readonly number[]; b: readonly number[] };
}

export interface OpenedState {
  /** 0: one closed block. 1: every plate apart. */
  open: number;
  /** For each plate, 0 to 1: how far it has come forward to be read. */
  focus: readonly number[];
  /** For each plate, 0 to 1: raised under the pointer. */
  lift: readonly number[];
  /** The sentence on its way through: 0 at the first plate, 4 at the fifth. Null when at rest. */
  pulse: number | null;
  /** 0 to 1: the predicted token has joined the sentence. */
  joined: number;
  yaw: number;
  pitch: number;
}

export interface Palette {
  plate: string;
  ink: string;
  line: string;
  kinds: Record<PlateKind, string>;
  param: string;
  mono: string;
}

export interface PlatePlace {
  /** Bottom center of the plate, and its box, in CSS pixels. */
  x: number;
  y: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

const W = 1.5;
const H = 2.75;
const DEPTH = 0.07;
const FRONT = DEPTH / 2;

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clean = (token: string) => token.trim() || '␣';

interface Plate {
  kind: PlateKind;
  group: THREE.Group;
  body: THREE.Mesh;
  /** Every colored part, with the color it has at rest. */
  parts: { material: THREE.MeshStandardMaterial; base: number }[];
  edge: THREE.MeshBasicMaterial;
  faders: THREE.Material[];
}

export class OpenedScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(9, 1, 1, 200);
  private root = new THREE.Group();
  private plates: Plate[] = [];
  private spark: THREE.Mesh;
  private sparkLight: THREE.PointLight;
  private rail: THREE.Mesh;
  private joinedChip?: THREE.Group;
  private topBar?: THREE.MeshStandardMaterial;
  private disposables: { dispose(): void }[] = [];
  private raycaster = new THREE.Raycaster();
  private width = 1;
  private height = 1;
  private tall = false;

  constructor(
    canvas: HTMLCanvasElement,
    private data: OpenedData,
    private palette: Palette,
  ) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.scene.add(this.root);
    this.scene.add(new THREE.AmbientLight(palette.ink, 1.15));
    const key = new THREE.DirectionalLight(palette.ink, 2.4);
    key.position.set(-4, 5, 7);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(palette.ink, 0.8);
    rim.position.set(5, 1, -3);
    this.scene.add(rim);

    for (const kind of PLATES) this.plates.push(this.buildPlate(kind));

    const glow = this.keep(new THREE.MeshBasicMaterial({ color: palette.ink }));
    this.spark = new THREE.Mesh(this.keep(new THREE.SphereGeometry(0.055, 20, 14)), glow);
    this.sparkLight = new THREE.PointLight(palette.ink, 0, 3.2, 1.6);
    this.root.add(this.spark, this.sparkLight);
    const railMaterial = this.keep(
      new THREE.MeshBasicMaterial({ color: palette.ink, transparent: true, opacity: 0.55 }),
    );
    this.rail = new THREE.Mesh(
      this.keep(new THREE.CylinderGeometry(0.007, 0.007, 1, 8)),
      railMaterial,
    );
    this.root.add(this.rail);
  }

  private keep<T extends { dispose(): void }>(thing: T): T {
    this.disposables.push(thing);
    return thing;
  }

  // ── Building the plates ────────────────────────────────────

  private buildPlate(kind: PlateKind): Plate {
    const color = this.palette.kinds[kind];
    const group = new THREE.Group();
    const fill = this.keep(
      new THREE.MeshBasicMaterial({ color: this.palette.plate, transparent: true }),
    );
    const body = new THREE.Mesh(this.keep(new RoundedBoxGeometry(W, H, DEPTH, 4, 0.03)), fill);
    body.userData.layer = 0;
    group.add(body);
    const edge = this.keep(new THREE.MeshBasicMaterial({ color, transparent: true }));
    group.add(new THREE.Mesh(this.keep(frame(W, H, 0.014)), edge));
    const plate: Plate = { kind, group, body, parts: [], edge, faders: [fill, edge] };
    body.userData.index = this.plates.length;
    this[`draw_${kind}`](plate);
    this.root.add(group);
    return plate;
  }

  private paint(plate: Plate, color = this.palette.kinds[plate.kind], glow = 0.35, opacity = 1) {
    const material = this.keep(
      new THREE.MeshStandardMaterial({
        color,
        emissive: color,
        emissiveIntensity: glow,
        roughness: 0.5,
        transparent: true,
        opacity,
      }),
    );
    material.userData.opacity = opacity;
    plate.parts.push({ material, base: glow });
    plate.faders.push(material);
    return material;
  }

  private add(plate: Plate, geometry: THREE.BufferGeometry, material: THREE.Material) {
    const mesh = new THREE.Mesh(this.keep(geometry), material);
    plate.group.add(mesh);
    return mesh;
  }

  /** Words are drawn on a canvas in the site's own mono font. */
  private text(plate: Plate, words: string, height: number, color: string, align: 'l' | 'c' | 'r') {
    const px = 72;
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d')!;
    const font = `500 ${px}px ${this.palette.mono}`;
    ctx.font = font;
    canvas.width = Math.ceil(ctx.measureText(words).width) + 8;
    canvas.height = Math.round(px * 1.4);
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.textBaseline = 'middle';
    ctx.fillText(words, 4, canvas.height / 2);
    const texture = this.keep(new THREE.CanvasTexture(canvas));
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 8;
    const material = this.keep(
      new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }),
    );
    plate.faders.push(material);
    const h = height * 1.4;
    const w = (h * canvas.width) / canvas.height;
    const mesh = this.add(plate, new THREE.PlaneGeometry(w, h), material);
    mesh.userData.layer = 3;
    mesh.userData.shift = align === 'l' ? w / 2 : align === 'r' ? -w / 2 : 0;
    return {
      mesh,
      at: (x: number, y: number, z: number) => mesh.position.set(x + mesh.userData.shift, y, z),
    };
  }

  private rowY(i: number, rows = this.data.tokens.length + 1) {
    return H / 2 - 0.2 - (i * (H - 0.4)) / (rows - 1);
  }

  private chip(plate: Plate, token: string, y: number) {
    const words = clean(token);
    const w = 0.13 + words.length * 0.093;
    const group = new THREE.Group();
    const box = this.add(
      plate,
      new RoundedBoxGeometry(w, 0.165, 0.05, 3, 0.022),
      this.paint(plate, this.palette.kinds.token, 0.12),
    );
    box.position.set(-W / 2 + 0.13 + w / 2, y, FRONT + 0.03);
    const label = this.text(plate, words, 0.125, this.palette.plate, 'c');
    label.at(box.position.x, y, FRONT + 0.058);
    group.add(box, label.mesh);
    plate.group.add(group);
    return group;
  }

  private draw_token(plate: Plate) {
    this.data.tokens.forEach((token, i) => this.chip(plate, token, this.rowY(i)));
    this.joinedChip = this.chip(plate, this.data.next[0].token, this.rowY(this.data.tokens.length));
  }

  private draw_vector(plate: Plate) {
    const { vectors } = this.data;
    const max = Math.max(...vectors.flat().map(Math.abs));
    const dims = vectors[0].length;
    const pitch = (W - 0.26) / dims;
    const box = new THREE.BoxGeometry(pitch * 0.8, 0.13, 1);
    const material = this.paint(plate, this.palette.ink, 0);
    material.color.set(0xffffff);
    const mesh = new THREE.InstancedMesh(this.keep(box), material, vectors.length * dims);
    const m = new THREE.Matrix4();
    const low = new THREE.Color(this.palette.plate);
    const high = new THREE.Color(this.palette.kinds.vector);
    vectors.forEach((row, i) =>
      row.forEach((value, j) => {
        const size = Math.sqrt(Math.abs(value) / max);
        const depth = 0.02 + 0.3 * size;
        m.makeScale(1, 1, depth);
        m.setPosition(-W / 2 + 0.13 + (j + 0.5) * pitch, this.rowY(i), FRONT + depth / 2);
        mesh.setMatrixAt(i * dims + j, m);
        mesh.setColorAt(
          i * dims + j,
          low.clone().lerp(high, 0.1 + 0.9 * (Math.abs(value) / max) ** 0.75),
        );
      }),
    );
    plate.group.add(mesh);
  }

  private draw_attention(plate: Plate) {
    const { attention, source, tokens } = this.data;
    const x = 0.42;
    const ball = this.keep(new THREE.SphereGeometry(0.042, 18, 12));
    const big = this.keep(new THREE.SphereGeometry(0.066, 20, 14));
    const dots = this.paint(plate);
    tokens.forEach((_, i) => {
      const dot = new THREE.Mesh(i === source ? big : ball, dots);
      dot.position.set(x, this.rowY(i), FRONT + 0.05);
      plate.group.add(dot);
    });
    attention.slice(0, source).forEach((weight, i) => {
      const from = new THREE.Vector3(x, this.rowY(source), FRONT + 0.05);
      const to = new THREE.Vector3(x, this.rowY(i), FRONT + 0.05);
      const reach = 0.14 + 0.42 * (from.distanceTo(to) / H) * 1.5;
      const bend = new THREE.Vector3(-reach * 1.35, 0, reach * 1.15);
      const curve = new THREE.CubicBezierCurve3(
        from,
        from.clone().add(bend),
        to.clone().add(bend),
        to,
      );
      this.add(
        plate,
        new THREE.TubeGeometry(curve, 48, 0.006 + 0.034 * weight, 10),
        this.paint(plate, undefined, 0.4, 0.35 + 0.65 * Math.sqrt(weight)),
      );
    });
  }

  private draw_param(plate: Plate) {
    const { weights } = this.data;
    const max = Math.max(...weights.flat().map(Math.abs));
    const spread = (n: number, i: number) => ((n - 1) / 2 - i) * (n > 5 ? 0.34 : 0.44);
    const left = weights.map(
      (_, i) => new THREE.Vector3(-0.44, spread(weights.length, i), FRONT + 0.08),
    );
    const right = weights[0].map(
      (_, j) => new THREE.Vector3(0.44, spread(weights[0].length, j), FRONT + 0.42),
    );
    const ball = this.keep(new THREE.SphereGeometry(0.066, 20, 14));
    const nodes = this.paint(plate);
    for (const at of [...left, ...right]) {
      const node = new THREE.Mesh(ball, nodes);
      node.position.copy(at);
      plate.group.add(node);
    }
    left.forEach((from, i) =>
      right.forEach((to, j) => {
        const size = Math.abs(weights[i][j]) / max;
        this.add(
          plate,
          new THREE.TubeGeometry(new THREE.LineCurve3(from, to), 1, 0.003 + 0.022 * size, 8),
          this.paint(plate, undefined, 0.3, 0.3 + 0.6 * size),
        );
      }),
    );
  }

  private draw_prob(plate: Plate) {
    const max = this.data.next[0].prob;
    this.data.next.forEach((option, i) => {
      const y = 0.96 - i * 0.48;
      const w = (W - 0.3) * (option.prob / max);
      const depth = 0.12 + (i === 0 ? 0.12 : 0);
      const material = this.paint(plate, undefined, i === 0 ? 0.4 : 0.12, i === 0 ? 1 : 0.75);
      if (i === 0) this.topBar = material;
      const bar = this.add(plate, new RoundedBoxGeometry(w, 0.17, depth, 3, 0.025), material);
      bar.position.set(-W / 2 + 0.15 + w / 2, y - 0.09, FRONT + depth / 2);
      this.text(plate, clean(option.token), 0.125, this.palette.ink, 'l').at(
        -W / 2 + 0.15,
        y + 0.11,
        FRONT + 0.01,
      );
      this.text(plate, `${(option.prob * 100).toFixed(1)}%`, 0.105, this.palette.ink, 'r').at(
        W / 2 - 0.14,
        y + 0.11,
        FRONT + 0.01,
      );
    });
  }

  /** The loss of every line for the lesson's 20 points, as a bowl you look down into. */
  private draw_grad(plate: Plate) {
    const { points, w: ws, b: bs } = this.data.loss;
    const mean = (f: (x: number, y: number) => number) =>
      points.reduce((s, [x, y]) => s + f(x, y), 0) / points.length;
    const [xx, x1, xy, y1, yy] = [
      mean((x) => x * x),
      mean((x) => x),
      mean((x, y) => x * y),
      mean((_, y) => y),
      mean((_, y) => y * y),
    ];
    const loss = (w: number, b: number) =>
      w * w * xx + 2 * w * b * x1 + b * b - 2 * w * xy - 2 * b * y1 + yy;
    const cw = ws[ws.length - 1];
    const cb = bs[bs.length - 1];
    const radius = 3.15;
    const top = loss(cw + radius, cb);
    const R = 0.63;
    const height = (value: number) => 0.55 * Math.min(1.15, value / top);
    const place = (w: number, b: number, up = 0) =>
      new THREE.Vector3(
        ((w - cw) / radius) * R,
        ((b - cb) / radius) * R * 1.5,
        FRONT + 0.03 + height(loss(w, b)) + up,
      );
    const rings = 22;
    const around = 72;
    const position: number[] = [];
    const color: number[] = [];
    const index: number[] = [];
    const low = new THREE.Color(this.palette.plate);
    const high = new THREE.Color(this.palette.kinds.grad);
    for (let r = 0; r <= rings; r++)
      for (let a = 0; a <= around; a++) {
        const q = (r / rings) * radius;
        const angle = (a / around) * Math.PI * 2;
        const w = cw + q * Math.cos(angle);
        const b = cb + q * Math.sin(angle);
        const at = place(w, b);
        position.push(at.x, at.y, at.z);
        const tone = low.clone().lerp(high, 0.12 + 0.75 * Math.min(1, loss(w, b) / top));
        color.push(tone.r, tone.g, tone.b);
        if (r < rings && a < around) {
          const i = r * (around + 1) + a;
          index.push(i, i + around + 1, i + 1, i + 1, i + around + 1, i + around + 2);
        }
      }
    const bowl = new THREE.BufferGeometry();
    bowl.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    bowl.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
    bowl.setIndex(index);
    bowl.computeVertexNormals();
    const surface = this.paint(plate, this.palette.ink, 0);
    surface.color.set(0xffffff);
    surface.vertexColors = true;
    surface.side = THREE.DoubleSide;
    this.add(plate, bowl, surface);
    for (const q of [0.25, 0.45, 0.65, 0.85, 1]) {
      const loop = Array.from({ length: 64 }, (_, a) => {
        const angle = (a / 64) * Math.PI * 2;
        return place(cw + q * radius * Math.cos(angle), cb + q * radius * Math.sin(angle), 0.006);
      });
      this.add(
        plate,
        new THREE.TubeGeometry(
          new THREE.CatmullRomCurve3(loop, true),
          96,
          q === 1 ? 0.011 : 0.005,
          6,
          true,
        ),
        this.paint(plate, undefined, 0.5, q === 1 ? 1 : 0.7),
      );
    }
    const steps = 24;
    const path = ws.slice(0, steps).map((w, i) => place(w, bs[i], 0.03));
    const blue = this.paint(plate, this.palette.param, 0.5);
    this.add(plate, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(path), 80, 0.013, 8), blue);
    const ball = this.add(plate, new THREE.SphereGeometry(0.06, 20, 14), blue);
    ball.position.copy(place(cw, cb, 0.06));
  }

  private draw_tool(plate: Plate) {
    ['search', 'read', 'run', 'write'].forEach((name, i) => {
      const y = 0.87 - i * 0.58;
      const tile = this.add(
        plate,
        new RoundedBoxGeometry(W - 0.34, 0.4, 0.1, 4, 0.045),
        this.paint(plate, undefined, 0.12),
      );
      tile.position.set(0, y, FRONT + 0.06);
      this.text(plate, name, 0.165, this.palette.plate, 'c').at(0, y, FRONT + 0.115);
    });
  }

  // ── One frame ──────────────────────────────────────────────

  resize(width: number, height: number) {
    this.width = width;
    this.height = height;
    this.tall = width < 640;
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
  }

  private rest(i: number, open: number, pose: { at: THREE.Vector3; turn: THREE.Euler }) {
    const k = i - (PLATES.length - 1) / 2;
    if (this.tall) {
      // On a phone the plates lie flat, one above the other.
      pose.turn.set(-1.02, 0, 0.62);
      pose.at.set(-0.62, lerp(-k * 0.17, -k * 1.32, open), 0);
    } else {
      pose.turn.set(0, -0.74, 0);
      const normal = new THREE.Vector3(0, 0, 1).applyEuler(pose.turn);
      pose.at.copy(normal.multiplyScalar(-k * 0.17)).lerp(new THREE.Vector3(k * 1.52, 0, 0), open);
    }
  }

  draw(state: OpenedState): PlatePlace[] {
    const focused = Math.max(...state.focus);
    // Fit: the row is about 11.4 wide and 3.6 high; the phone's stack about 3.2 by 10.6.
    const [fitW, fitH] = this.tall
      ? [lerp(3.75, 2.2, focused), lerp(10.4, 3.4, focused)]
      : [10.45, 3.3];
    const tan = Math.tan((this.camera.fov * Math.PI) / 360);
    const distance = Math.max(fitH / 2 / tan, fitW / 2 / tan / this.camera.aspect);
    this.camera.position.set(0, this.tall ? 0 : distance * 0.13, distance);
    this.camera.lookAt(0, 0, 0);
    this.camera.updateProjectionMatrix();
    this.root.rotation.set(state.pitch, state.yaw, 0);

    const pose = { at: new THREE.Vector3(), turn: new THREE.Euler() };
    const reading = new THREE.Vector3(this.tall ? 0 : -2.7, this.tall ? 0 : 0.4, 3);
    this.plates.forEach((plate, i) => {
      const f = state.focus[i];
      this.rest(i, state.open, pose);
      const lift = state.lift[i] * (1 - focused);
      pose.at.y += lift * (this.tall ? 0.12 : 0.14);
      const q = new THREE.Quaternion().setFromEuler(pose.turn);
      const front = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.06, -0.36, 0));
      plate.group.position.copy(pose.at).lerp(reading, f);
      plate.group.quaternion.copy(q.slerp(front, f));
      const size = lerp(1, 0.96, f);
      // Closed, the plates are pressed flat so that nothing pokes through its neighbor.
      plate.group.scale.set(size, size, size * lerp(lerp(0.12, 1, state.open), 1, f));
      // Painted back to front: the first plate is the nearest, and the one being read is on top.
      plate.group.traverse((part) => {
        const depth = f > 0.01 ? 20 : PLATES.length - i;
        part.renderOrder = depth * 10 + ((part.userData.layer as number | undefined) ?? 2);
      });

      const near =
        state.pulse === null || i > 4 ? 0 : Math.max(0, 1 - Math.abs(state.pulse - i) * 1.4);
      const away = focused * (1 - f);
      const alpha = 1 - 0.93 * away;
      for (const { material, base } of plate.parts)
        material.emissiveIntensity = base + 0.75 * near + 0.12 * lift;
      plate.edge.color
        .set(this.palette.kinds[plate.kind])
        .lerp(new THREE.Color(this.palette.ink), 0.75 * near);
      for (const material of plate.faders) {
        const own = (material.userData.opacity as number | undefined) ?? 1;
        material.opacity =
          own * alpha * (material === plate.edge ? 0.8 + 0.2 * Math.max(f, lift, near) : 1);
      }
      plate.group.visible = alpha > 0.08;
    });

    if (this.joinedChip) {
      this.joinedChip.visible = state.joined > 0;
      this.joinedChip.scale.setScalar(Math.max(0.001, state.joined));
    }

    // The line the sentence travels on joins the first five plates.
    const a = this.plates[0].group.position;
    const b = this.plates[4].group.position;
    const railOn = state.open * (1 - focused);
    this.rail.visible = railOn > 0.02;
    (this.rail.material as THREE.MeshBasicMaterial).opacity = 0.5 * railOn;
    this.rail.position.copy(a).lerp(b, 0.5);
    this.rail.scale.set(1, a.distanceTo(b), 1);
    this.rail.quaternion.setFromUnitVectors(
      new THREE.Vector3(0, 1, 0),
      b.clone().sub(a).normalize(),
    );
    const running = state.pulse !== null && state.pulse >= 0 && state.pulse <= 4;
    this.spark.visible = running;
    this.sparkLight.intensity = running ? 5 : 0;
    if (running) {
      const at = a.clone().lerp(b, state.pulse! / 4);
      this.spark.position.copy(at);
      this.sparkLight.position.copy(at).add(new THREE.Vector3(0, 0, 0.5));
    }

    this.renderer.render(this.scene, this.camera);
    return this.plates.map((plate) => this.place(plate));
  }

  private place(plate: Plate): PlatePlace {
    const box = { left: Infinity, right: -Infinity, top: Infinity, bottom: -Infinity };
    const point = new THREE.Vector3();
    for (const [x, y] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ]) {
      point.set((x * W) / 2, (y * H) / 2, 0);
      plate.group.localToWorld(point).project(this.camera);
      const px = ((point.x + 1) / 2) * this.width;
      const py = ((1 - point.y) / 2) * this.height;
      box.left = Math.min(box.left, px);
      box.right = Math.max(box.right, px);
      box.top = Math.min(box.top, py);
      box.bottom = Math.max(box.bottom, py);
    }
    return { ...box, x: (box.left + box.right) / 2, y: box.bottom };
  }

  /** The plate under a point given in CSS pixels, or null. */
  pick(x: number, y: number): number | null {
    this.raycaster.setFromCamera(
      new THREE.Vector2((x / this.width) * 2 - 1, 1 - (y / this.height) * 2),
      this.camera,
    );
    const bodies = this.plates.filter((p) => p.group.visible).map((p) => p.body);
    const hit = this.raycaster.intersectObjects(bodies, false)[0];
    return hit ? (hit.object.userData.index as number) : null;
  }

  dispose() {
    for (const thing of this.disposables) thing.dispose();
    this.renderer.dispose();
  }
}

/** A thin rounded frame that sits just in front of a plate. */
function frame(w: number, h: number, thickness: number): THREE.BufferGeometry {
  const rounded = (path: THREE.Path, x: number, y: number, r: number) => {
    path.moveTo(-x + r, -y);
    path.lineTo(x - r, -y);
    path.quadraticCurveTo(x, -y, x, -y + r);
    path.lineTo(x, y - r);
    path.quadraticCurveTo(x, y, x - r, y);
    path.lineTo(-x + r, y);
    path.quadraticCurveTo(-x, y, -x, y - r);
    path.lineTo(-x, -y + r);
    path.quadraticCurveTo(-x, -y, -x + r, -y);
    return path;
  };
  const shape = rounded(new THREE.Shape(), w / 2, h / 2, 0.07) as THREE.Shape;
  shape.holes.push(rounded(new THREE.Path(), w / 2 - thickness, h / 2 - thickness, 0.06));
  const geometry = new THREE.ShapeGeometry(shape, 6);
  geometry.translate(0, 0, FRONT + 0.003);
  return geometry;
}
