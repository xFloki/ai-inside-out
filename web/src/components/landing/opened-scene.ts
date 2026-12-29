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
  /** The sentence on its way through: 0 to 1 at the first plate, 4 to 5 at the fifth. Null at rest. */
  pulse: number | null;
  /** 0 to 1: the predicted token has joined the sentence. */
  joined: number;
  /** How far every plate has turned on its own axis. */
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
const DEPTH = 0.13;
const FRONT = DEPTH / 2;
/** From one plate to the next when open. Wider than a plate, so they can turn without touching. */
const SPACING = 1.66;

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clean = (token: string) => token.trim() || '␣';

interface Plate {
  kind: PlateKind;
  group: THREE.Group;
  body: THREE.Mesh;
  edge: THREE.MeshBasicMaterial;
  /** Every material of the drawing, with its color and strength at rest. */
  parts: { material: Tinted; color: THREE.Color; strength: number }[];
  solid: THREE.Material[];
}
type Tinted = THREE.MeshBasicMaterial | THREE.MeshLambertMaterial;

export class OpenedScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(9, 1, 1, 200);
  private root = new THREE.Group();
  private plates: Plate[] = [];
  private joinedChip?: THREE.Group;
  private disposables: { dispose(): void }[] = [];
  private raycaster = new THREE.Raycaster();
  private width = 1;
  private height = 1;
  private tall = false;
  private readonly white = new THREE.Color(0xffffff);

  constructor(
    canvas: HTMLCanvasElement,
    private data: OpenedData,
    private palette: Palette,
  ) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.scene.add(this.root);
    // Soft light from the upper left, only to tell the top of a relief from its sides.
    this.scene.add(new THREE.AmbientLight(0xffffff, 1.9));
    const key = new THREE.DirectionalLight(0xffffff, 1.5);
    key.position.set(-3, 5, 8);
    this.scene.add(key);

    for (const kind of PLATES) this.plates.push(this.buildPlate(kind));
  }

  private keep<T extends { dispose(): void }>(thing: T): T {
    this.disposables.push(thing);
    return thing;
  }

  // ── Building the plates ────────────────────────────────────

  private buildPlate(kind: PlateKind): Plate {
    const color = this.palette.kinds[kind];
    const group = new THREE.Group();
    // A slab: its sides carry the plate's color, its face is dark like a screen.
    const side = new THREE.Color(this.palette.plate).lerp(new THREE.Color(color), 0.34);
    const slab = this.keep(
      new THREE.MeshBasicMaterial({
        color: side,
        transparent: true,
        // The face lies right on the slab, so the slab gives way or the two would flicker.
        polygonOffset: true,
        polygonOffsetFactor: 1,
        polygonOffsetUnits: 16,
      }),
    );
    const fill = this.keep(
      new THREE.MeshBasicMaterial({ color: this.palette.plate, transparent: true }),
    );
    const body = new THREE.Mesh(this.keep(new RoundedBoxGeometry(W, H, DEPTH, 4, 0.05)), slab);
    body.userData.layer = 0;
    body.userData.index = this.plates.length;
    const face = new THREE.Mesh(this.keep(new THREE.ShapeGeometry(rounded(W, H, 0.07), 6)), fill);
    face.position.z = FRONT + 0.001;
    face.userData.layer = 1;
    const edge = this.keep(new THREE.MeshBasicMaterial({ color, transparent: true }));
    group.add(body, face, new THREE.Mesh(this.keep(outline(W, H, 0.012, 0.07)), edge));
    const plate: Plate = { kind, group, body, solid: [slab, fill], edge, parts: [] };
    this[`draw_${kind}`](plate);
    this.root.add(group);
    return plate;
  }

  /** `solid` parts take the light, so their depth shows. The rest is flat color, like ink. */
  private paint(
    plate: Plate,
    { color = this.palette.kinds[plate.kind], strength = 1, solid = false } = {},
  ): Tinted {
    const options = { color, transparent: true, opacity: strength };
    const material = this.keep(
      solid ? new THREE.MeshLambertMaterial(options) : new THREE.MeshBasicMaterial(options),
    );
    plate.parts.push({ material, color: new THREE.Color(color), strength });
    return material;
  }

  private add(plate: Plate, geometry: THREE.BufferGeometry, material: THREE.Material) {
    const mesh = new THREE.Mesh(this.keep(geometry), material);
    plate.group.add(mesh);
    return mesh;
  }

  /** Words are drawn on a canvas in the site's own mono font. */
  private text(
    plate: Plate,
    words: string,
    height: number,
    color: string,
    align: 'l' | 'c' | 'r',
    strength = 1,
  ) {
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
    const material = this.paint(plate, { color: '#ffffff', strength });
    material.map = texture;
    material.depthWrite = false;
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

  /** A token. The one the drawings follow is solid; the others are only outlined. */
  private chip(plate: Plate, token: string, y: number, main: boolean) {
    const words = clean(token);
    const w = 0.15 + words.length * 0.0885;
    const x = -W / 2 + 0.17 + w / 2;
    const h = 0.158;
    const group = new THREE.Group();
    if (main) {
      const box = new RoundedBoxGeometry(w, h, 0.05, 3, 0.024);
      const tile = this.add(plate, box, this.paint(plate, { solid: true }));
      tile.position.set(x, y, FRONT + 0.025);
      group.add(tile);
    } else {
      const line = this.add(
        plate,
        outline(w, h, 0.007, 0.03),
        this.paint(plate, { strength: 0.42 }),
      );
      line.position.set(x, y, 0);
      group.add(line);
    }
    const color = main ? this.palette.plate : this.palette.kinds.token;
    const label = this.text(plate, words, 0.13, color, 'c');
    label.at(x, y - 0.004, FRONT + (main ? 0.054 : 0.006));
    group.add(label.mesh);
    plate.group.add(group);
    return group;
  }

  private draw_token(plate: Plate) {
    const { tokens, source, next } = this.data;
    tokens.forEach((token, i) => this.chip(plate, token, this.rowY(i), i === source));
    this.joinedChip = this.chip(plate, next[0].token, this.rowY(tokens.length), true);
  }

  /** One row of cells per token, on the same lines as the tokens. A larger number stands higher. */
  private draw_vector(plate: Plate) {
    const { vectors, source } = this.data;
    const max = Math.max(...vectors.flat().map(Math.abs));
    const dims = vectors[0].length;
    const pitch = (W - 0.34) / dims;
    const box = this.keep(new THREE.BoxGeometry(pitch * 0.76, pitch * 1.08, 1));
    const m = new THREE.Matrix4();
    const low = new THREE.Color(this.palette.plate);
    const high = new THREE.Color(this.palette.kinds.vector);
    const cells = (rows: number[], strength: number) => {
      const material = this.paint(plate, { color: '#ffffff', strength, solid: true });
      const mesh = new THREE.InstancedMesh(box, material, rows.length * dims);
      rows.forEach((i, r) =>
        vectors[i].forEach((value, j) => {
          const size = Math.sqrt(Math.abs(value) / max);
          const depth = 0.012 + 0.05 * size * size;
          m.makeScale(1, 1, depth);
          m.setPosition(-W / 2 + 0.17 + (j + 0.5) * pitch, this.rowY(i), FRONT + depth / 2);
          mesh.setMatrixAt(r * dims + j, m);
          mesh.setColorAt(r * dims + j, low.clone().lerp(high, 0.14 + 0.86 * size));
        }),
      );
      plate.group.add(mesh);
    };
    cells(
      vectors.map((_, i) => i).filter((i) => i !== source),
      0.6,
    );
    cells([source], 1);
  }

  private draw_attention(plate: Plate) {
    const { attention, source, tokens } = this.data;
    const x = 0.02;
    const z = FRONT + 0.012;
    const looked = attention.indexOf(Math.max(...attention.slice(0, source)));
    const dot = this.keep(new THREE.CircleGeometry(0.026, 24));
    const big = this.keep(new THREE.CircleGeometry(0.05, 32));
    const quiet = this.paint(plate, { strength: 0.5 });
    const loud = this.paint(plate);
    tokens.forEach((token, i) => {
      const main = i === source || i === looked;
      const mesh = new THREE.Mesh(main ? big : dot, main ? loud : quiet);
      mesh.position.set(x, this.rowY(i), z + 0.004);
      plate.group.add(mesh);
      if (main)
        this.text(plate, clean(token), 0.13, this.palette.ink, 'l').at(
          x + 0.12,
          this.rowY(i),
          z + 0.002,
        );
    });
    const span = this.rowY(0) - this.rowY(source);
    attention.slice(0, source).forEach((weight, i) => {
      const from = new THREE.Vector3(x, this.rowY(source), z);
      const to = new THREE.Vector3(x, this.rowY(i), z);
      const reach = 0.74 * (from.distanceTo(to) / span) ** 0.85;
      const bend = new THREE.Vector3(-reach, 0, reach * 0.42);
      const curve = new THREE.CubicBezierCurve3(
        from,
        from.clone().add(bend),
        to.clone().add(bend),
        to,
      );
      this.add(
        plate,
        new THREE.TubeGeometry(curve, 56, 0.004 + 0.02 * weight, 10),
        this.paint(plate, { strength: 0.28 + 0.72 * Math.sqrt(weight) }),
      );
    });
  }

  private draw_param(plate: Plate) {
    const { weights } = this.data;
    const max = Math.max(...weights.flat().map(Math.abs));
    const tall = H - 0.62;
    const column = (n: number, x: number, z: number) =>
      Array.from(
        { length: n },
        (_, i) => new THREE.Vector3(x, tall / 2 - (i * tall) / (n - 1), FRONT + z),
      );
    const left = column(weights.length, -0.5, 0.03);
    const right = column(weights[0].length, 0.5, 0.16);
    const ball = this.keep(new THREE.SphereGeometry(0.045, 24, 16));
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
          new THREE.TubeGeometry(new THREE.LineCurve3(from, to), 1, 0.0035 + 0.011 * size, 8),
          this.paint(plate, { strength: 0.24 + 0.74 * size ** 1.4 }),
        );
      }),
    );
  }

  private draw_prob(plate: Plate) {
    const max = this.data.next[0].prob;
    const left = -W / 2 + 0.17;
    const full = W - 0.34;
    const h = 0.07;
    this.data.next.forEach((option, i) => {
      const y = 0.98 - i * 0.49;
      const w = full * (option.prob / max);
      const main = i === 0;
      const track = this.add(
        plate,
        new THREE.PlaneGeometry(full, h),
        this.paint(plate, { strength: 0.14 }),
      );
      track.position.set(0, y - 0.09, FRONT + 0.004);
      const bar = this.add(
        plate,
        new RoundedBoxGeometry(w, h, main ? 0.08 : 0.04, 3, 0.018),
        this.paint(plate, { strength: main ? 1 : 0.6, solid: true }),
      );
      bar.position.set(left + w / 2, y - 0.09, FRONT + (main ? 0.04 : 0.02));
      const seen = main ? 1 : 0.75;
      const z = FRONT + 0.008;
      this.text(plate, clean(option.token), 0.15, this.palette.ink, 'l', seen).at(
        left,
        y + 0.07,
        z,
      );
      this.text(plate, `${(option.prob * 100).toFixed(1)}%`, 0.115, this.palette.ink, 'r', seen).at(
        -left,
        y + 0.07,
        z,
      );
    });
  }

  /**
   * The loss of every line for the lesson's 20 points, as a map: each ring joins the lines with the
   * same loss, and stands higher the larger it is. The path goes down to the lowest point.
   */
  private draw_grad(plate: Plate) {
    const { points, w: ws, b: bs } = this.data.loss;
    const mean = (f: (x: number) => number) =>
      points.reduce((sum, [x]) => sum + f(x), 0) / points.length;
    const xx = mean((x) => x * x);
    const x1 = mean((x) => x);
    const cw = ws[ws.length - 1];
    const cb = bs[bs.length - 1];
    /** How much more loss than at the lowest point: exact, because this loss is quadratic. */
    const extra = (dw: number, db: number) => dw * dw * xx + 2 * dw * db * x1 + db * db;
    const top = extra(ws[0] - cw, bs[0] - cb) * 1.2;
    const spread = xx - x1 * x1;
    const scaleW = 0.53 / Math.sqrt(top / spread);
    const scaleB = 0.98 / Math.sqrt((top * xx) / spread);
    const place = (dw: number, db: number, up = 0) =>
      new THREE.Vector3(dw * scaleW, db * scaleB, FRONT + 0.015 + 0.2 * (extra(dw, db) / top) + up);
    const rings = 8;
    for (let k = 1; k <= rings; k++) {
      const level = top * (k / rings) ** 2;
      const loop = Array.from({ length: 72 }, (_, a) => {
        const angle = (a / 72) * Math.PI * 2;
        const [c, d] = [Math.cos(angle), Math.sin(angle)];
        const q = Math.sqrt(level / extra(c, d));
        return place(q * c, q * d);
      });
      this.add(
        plate,
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(loop, true), 128, 0.0065, 6, true),
        this.paint(plate, { strength: 1 - 0.62 * ((k - 1) / (rings - 1)) }),
      );
    }
    const path = ws.slice(0, 24).map((w, i) => place(w - cw, bs[i] - cb, 0.02));
    const blue = this.paint(plate, { color: this.palette.param });
    this.add(plate, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(path), 80, 0.011, 8), blue);
    this.add(plate, new THREE.SphereGeometry(0.03, 20, 14), blue).position.copy(path[0]);
    this.add(plate, new THREE.SphereGeometry(0.055, 24, 16), blue).position.copy(place(0, 0, 0.04));
  }

  private draw_tool(plate: Plate) {
    const [w, h] = [W - 0.34, 0.4];
    ['search', 'read', 'run', 'write'].forEach((name, i) => {
      const y = 0.87 - i * 0.58;
      const main = i === 0;
      const tile = main
        ? this.add(
            plate,
            new RoundedBoxGeometry(w, h, 0.07, 4, 0.034),
            this.paint(plate, { solid: true }),
          )
        : this.add(plate, outline(w, h, 0.009, 0.06), this.paint(plate, { strength: 0.6 }));
      tile.position.set(0, y, main ? FRONT + 0.035 : 0);
      const color = main ? this.palette.plate : this.palette.kinds.tool;
      this.text(plate, name, 0.165, color, 'c').at(0, y, FRONT + (main ? 0.075 : 0.006));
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
      pose.turn.set(0, lerp(-0.74, -0.5, open), 0);
      const normal = new THREE.Vector3(0, 0, 1).applyEuler(pose.turn);
      pose.at
        .copy(normal.multiplyScalar(-k * 0.17))
        .lerp(new THREE.Vector3(k * SPACING, 0, 0), open);
    }
  }

  draw(state: OpenedState): PlatePlace[] {
    const focused = Math.max(...state.focus);
    // Fit: the row at its widest, every plate facing the reader; or the phone's stack.
    const [fitW, fitH] = this.tall
      ? [lerp(3.75, 2.2, focused), lerp(10.4, 3.4, focused)]
      : [SPACING * 6 + W + 0.35, 3.2];
    const tan = Math.tan((this.camera.fov * Math.PI) / 360);
    const distance = Math.max(fitH / 2 / tan, fitW / 2 / tan / this.camera.aspect);
    this.camera.position.set(0, this.tall ? 0 : distance * 0.13, distance);
    // A tight depth range, so that surfaces almost touching do not flicker.
    this.camera.near = distance - 12;
    this.camera.far = distance + 12;
    this.camera.lookAt(0, 0, 0);
    this.camera.updateProjectionMatrix();

    const pose = { at: new THREE.Vector3(), turn: new THREE.Euler() };
    const reading = new THREE.Vector3(this.tall ? 0 : -2.9, this.tall ? 0 : 0.34, 3);
    this.plates.forEach((plate, i) => {
      const f = state.focus[i];
      this.rest(i, state.open, pose);
      const near = state.pulse === null || i > 4 ? 0 : during(state.pulse - i);
      const lift = Math.max(state.lift[i], near) * (1 - focused);
      pose.at.y += lift * (this.tall ? 0.12 : 0.14);
      // Each plate turns on its own axis, so the row never leaves its place.
      if (this.tall) pose.turn.z += state.yaw * 0.5;
      else pose.turn.y += state.yaw * state.open;
      pose.turn.x += state.pitch * state.open;
      const q = new THREE.Quaternion().setFromEuler(pose.turn);
      const front = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.06, -0.36, 0));
      plate.group.position.copy(pose.at).lerp(reading, f);
      plate.group.quaternion.copy(q.slerp(front, f));
      const size = lerp(1, this.tall ? 0.96 : 0.98, f);
      // Closed, the plates are pressed flat so that nothing pokes through its neighbor.
      plate.group.scale.set(size, size, size * lerp(lerp(0.12, 1, state.open), 1, f));
      // Painted back to front: the first plate is the nearest, and the one being read is on top.
      plate.group.traverse((part) => {
        const depth = f > 0.01 ? 20 : PLATES.length - i;
        part.renderOrder = depth * 10 + ((part.userData.layer as number | undefined) ?? 2);
      });

      const away = focused * (1 - f);
      // While the sentence is at one plate, the others step back.
      const waiting = state.pulse === null ? 0 : 1 - near;
      const alpha = (1 - 0.93 * away) * (1 - 0.6 * waiting);
      for (const { material, color, strength } of plate.parts) {
        const lit = Math.max(near, 0.5 * lift, f);
        material.opacity = alpha * lerp(strength, Math.min(1, strength * 1.5), lit);
        material.color.copy(color).lerp(this.white, 0.12 * near);
      }
      for (const material of plate.solid) material.opacity = 1 - 0.93 * away;
      plate.edge.opacity = alpha * lerp(0.5, 1, Math.max(f, lift));
      plate.group.visible = away < 0.99;
    });

    if (this.joinedChip) {
      this.joinedChip.visible = state.joined > 0;
      this.joinedChip.scale.setScalar(Math.max(0.001, state.joined));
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

/** 1 while `t` is inside a plate's turn, with soft ends. */
const during = (t: number) => {
  const edge = Math.max(0, Math.min(1, t / 0.2, (1 - t) / 0.2));
  return edge * edge * (3 - 2 * edge);
};

function trace<T extends THREE.Path>(path: T, w: number, h: number, r: number): T {
  const [x, y] = [w / 2, h / 2];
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
}
const rounded = (w: number, h: number, r: number) => trace(new THREE.Shape(), w, h, r);

/** A thin rounded outline that sits just in front of a plate. */
function outline(w: number, h: number, thickness: number, radius: number): THREE.BufferGeometry {
  const shape = rounded(w, h, radius);
  shape.holes.push(
    trace(new THREE.Path(), w - 2 * thickness, h - 2 * thickness, radius - thickness),
  );
  const geometry = new THREE.ShapeGeometry(shape, 6);
  geometry.translate(0, 0, FRONT + 0.003);
  return geometry;
}
