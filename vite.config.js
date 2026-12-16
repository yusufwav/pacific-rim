import { defineConfig } from 'vite';

// tools/ holds screenshot harnesses and their PNG output. Watching it makes
// Vite's Windows file watcher crash with EBUSY whenever a screenshot is
// written or read back, so exclude it (and build output) from watching.
export default defineConfig({
  // The GitHub repo (and therefore the Pages URL) is yusufwav/pacific-rim, so
  // Pages serves the site under /pacific-rim/. Dev and preview stay at root.
  base: process.env.GHPAGES ? '/pacific-rim/' : '/',
  server: {
    watch: {
      ignored: ['**/tools/**', '**/dist/**'],
    },
  },
});
