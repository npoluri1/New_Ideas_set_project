// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/vite.config.js
// Purpose: Minimal Vite configuration for the React simple example.
// Execution guide: vite serves src/main.jsx on dev; plugin-react enables JSX.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
