import { defineConfig } from 'vitest/config';
import { fileURLToPath } from 'node:url';

const r = (p: string) => fileURLToPath(new URL(p, import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      '@kit': r('./src/kit'),
      '@core': r('./src/lib/core'),
      '@lessons': r('./src/lessons'),
      '@': r('./src'),
    },
  },
  test: { include: ['src/**/*.test.ts'], environment: 'node' },
});
