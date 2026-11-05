// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/main.jsx
// Purpose: Entry point — mounts the App component into #root.
// Execution guide: createRoot(...).render() is React 18's concurrent-style API.
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>
);
