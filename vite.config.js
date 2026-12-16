import { defineConfig } from 'vite';

// tools/ holds screenshot harnesses and their PNG output. Watching it makes
// Vite's Windows file watcher crash with EBUSY whenever a screenshot is
// written or read back, so exclude it (and build output) from watching.
export default defineConfig({
  server: {
    watch: {
      ignored: ['**/tools/**', '**/dist/**'],
    },
  },
});
