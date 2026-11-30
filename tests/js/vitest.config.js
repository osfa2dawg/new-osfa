import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    include: ['specs/**/*.test.js'],
    globalSetup: ['./global-setup.js'],
    // Each test builds its own jsdom window; vitest itself runs in node.
    environment: 'node',
  },
});
