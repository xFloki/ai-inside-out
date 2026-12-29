/** Shapes of the files written by lessons/m09_generative_media/l05_vision_language/export.py. */
export const LESSON = 'm09_generative_media/l05_vision_language';

export interface Photos {
  names: string[];
  stickers: string[];
  images: { name: string; sticker: string; src: string }[];
}

export interface TinyClip {
  captions: string[];
  held_out: boolean[];
  /** Eight drawings, 24 × 24 pixels × RGB, 0 to 255. */
  images: number[][][][];
  scale: number;
  frames: { step: number; loss: number; cosines: number[][] }[];
  accuracy_seen: number;
  accuracy_held_out: number;
}

export interface Clip {
  model: string;
  scale: number;
  groups: Record<string, string[]>;
  templates: string[];
}

export interface Answers {
  model: string;
  questions: string[];
  answers: {
    photo: string;
    sticker: string;
    question: string;
    before: string[];
    image_tokens: number;
    after: string[];
    answer: { text: string; p: number }[];
  }[];
}
