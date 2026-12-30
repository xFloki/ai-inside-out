/**
 * Small glowing or smoky dots by the hundred: embers, drops, ash, stars.
 *
 * One pool is one draw call. `emit` starts a dot and forgets it; `step` moves all of them.
 */
import * as THREE from 'three';

export interface Dot {
  at: [number, number, number];
  /** Meters a second. */
  go?: [number, number, number];
  color: THREE.Color;
  /** Meters across, at the start and at the end of its life. */
  size: number;
  grow?: number;
  life: number;
  /** Meters a second, every second. Below zero it falls. */
  lift?: number;
  /** How quickly the air slows it down. */
  drag?: number;
  alpha?: number;
}

export class Sparks {
  readonly points: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private dots: (Dot & { age: number })[] = [];
  private spots: Float32Array;
  private tint: Float32Array;
  private wide: Float32Array;

  constructor(
    private readonly most: number,
    /** Glowing dots add their light to what is behind them. */
    glows: boolean,
  ) {
    this.spots = new Float32Array(most * 3);
    this.tint = new Float32Array(most * 4);
    this.wide = new Float32Array(most);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(this.spots, 3));
    geometry.setAttribute('tint', new THREE.BufferAttribute(this.tint, 4));
    geometry.setAttribute('wide', new THREE.BufferAttribute(this.wide, 1));
    const material = new THREE.ShaderMaterial({
      uniforms: { scale: { value: 400 } },
      vertexShader: `
        attribute vec4 tint; attribute float wide; uniform float scale; varying vec4 ink;
        void main() {
          ink = tint;
          vec4 eye = modelViewMatrix * vec4(position, 1.0);
          gl_PointSize = min(260.0, wide * scale / max(0.3, -eye.z));
          gl_Position = projectionMatrix * eye;
        }`,
      fragmentShader: `
        varying vec4 ink;
        void main() {
          float far = length(gl_PointCoord - 0.5) * 2.0;
          float soft = ${glows ? 'pow(max(0.0, 1.0 - far), 1.6)' : 'smoothstep(1.0, 0.35, far)'};
          if (soft * ink.a < 0.004) discard;
          gl_FragColor = vec4(ink.rgb, ink.a * soft);
          #include <colorspace_fragment>
        }`,
      transparent: true,
      depthWrite: false,
      blending: glows ? THREE.AdditiveBlending : THREE.NormalBlending,
    });
    this.points = new THREE.Points(geometry, material);
    this.points.frustumCulled = false;
  }

  emit(dot: Dot) {
    if (this.dots.length >= this.most) this.dots.shift();
    this.dots.push({ ...dot, age: 0 });
  }
  clear() {
    this.dots = [];
  }

  /** `scale`: how many pixels one meter takes at one meter from the eye. */
  step(dt: number, scale: number) {
    this.points.material.uniforms.scale.value = scale;
    this.dots = this.dots.filter((d) => (d.age += dt) < d.life);
    this.dots.forEach((d, i) => {
      const go = (d.go ??= [0, 0, 0]);
      go[1] += (d.lift ?? 0) * dt;
      const slow = Math.exp(-(d.drag ?? 0) * dt);
      for (let k = 0; k < 3; k++) {
        go[k] *= slow;
        d.at[k] += go[k] * dt;
      }
      // Whatever falls stays on the floor.
      if (d.at[1] < 0.03 && go[1] < 0) {
        d.at[1] = 0.03;
        go[1] *= -0.25;
        go[0] *= 0.6;
        go[2] *= 0.6;
      }
      this.spots.set(d.at, 3 * i);
      const k = d.age / d.life;
      this.tint.set(
        [d.color.r, d.color.g, d.color.b, (d.alpha ?? 1) * Math.min(1, 8 * k + 0.3) * (1 - k)],
        4 * i,
      );
      this.wide[i] = d.size + ((d.grow ?? d.size * 0.4) - d.size) * k;
    });
    const { geometry } = this.points;
    geometry.setDrawRange(0, this.dots.length);
    for (const name of ['position', 'tint', 'wide']) geometry.getAttribute(name).needsUpdate = true;
  }

  dispose() {
    this.points.geometry.dispose();
    this.points.material.dispose();
  }
}
