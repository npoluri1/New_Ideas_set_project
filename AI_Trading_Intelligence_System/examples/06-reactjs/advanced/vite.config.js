// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/vite.config.js
// Purpose: Minimal Vite configuration for the React advanced (bank-grade) example.
// Execution guide: vite serves the order-desk app on port 5175.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: { port: 5175 },
});
