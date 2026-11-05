// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/vite.config.js
// Purpose: Minimal Vite configuration for the React medium example.
// Execution guide: vite serves the live-ticker app on port 5174.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: { port: 5174 },
});
