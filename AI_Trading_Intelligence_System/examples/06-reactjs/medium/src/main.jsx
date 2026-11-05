// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/src/main.jsx
// Purpose: Entry point — mounts the live-ticker App into #root.
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>
);
