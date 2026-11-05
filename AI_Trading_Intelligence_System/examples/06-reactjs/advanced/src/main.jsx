// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/main.jsx
// Purpose: Entry point — mounts the order-desk App inside an ErrorBoundary.
// Execution guide: ErrorBoundary must wrap the tree at the top so a render
//            failure anywhere below shows a fallback instead of a blank screen.
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>
);
