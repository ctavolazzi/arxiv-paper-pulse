import { defineConfig } from 'vite';

export default defineConfig({
  root: '.',
  server: {
    port: 3000,
    open: true,
    watch: {
      usePolling: true
    }
  },
  build: {
    rollupOptions: {
      input: {
        main: 'index.html',
        bot: 'bot_demo.html',
        manager: 'work_effort_manager.html',
        tests: 'test_suite.html',
        nova: 'nova_app.html',
        debug: 'bot_debug_panel.html'
      }
    },
    outDir: 'dist'
  }
});

