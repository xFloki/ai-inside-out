import { SAMPLE_RATE } from './data';

/** Plays one sound at a time. Create it in the browser only, after a click. */
export class Player {
  playing = $state(false);
  #context: AudioContext | null = null;
  #source: AudioBufferSourceNode | null = null;

  play(samples: Float32Array, from = 0): void {
    this.stop();
    this.#context ??= new AudioContext();
    void this.#context.resume();
    const buffer = this.#context.createBuffer(1, Math.max(1, samples.length), SAMPLE_RATE);
    buffer.copyToChannel(new Float32Array(samples), 0);
    const source = this.#context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.#context.destination);
    source.onended = () => {
      if (this.#source === source) this.playing = false;
    };
    source.start(0, Math.min(from, buffer.duration));
    this.#source = source;
    this.playing = true;
  }

  stop(): void {
    const source = this.#source;
    this.#source = null;
    this.playing = false;
    source?.stop();
  }

  close(): void {
    this.stop();
    void this.#context?.close();
    this.#context = null;
  }
}
