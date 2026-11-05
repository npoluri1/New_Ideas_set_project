// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/components/ErrorBoundary.jsx
// Purpose: Class component that catches render/lifecycle errors in its subtree
//          and renders a fallback UI. Function components cannot catch errors
//          from their own render, so a class boundary is the tool for this.
// Execution guide: wrap the app root; state.error is set by componentDidCatch.
import { Component } from 'react';

export default class ErrorBoundary extends Component {
  state = { error: null };

  // Purpose: React calls this when a descendant throws during render.
  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error('ErrorBoundary caught:', error, info);
  }

  render() {
    if (this.state.error) {
      return (
        <div style={{ fontFamily: 'Inter, system-ui, sans-serif', maxWidth: 480, margin: '40px auto', color: '#0f172a' }}>
          <h2>Something went wrong</h2>
          <pre style={{ whiteSpace: 'pre-wrap', background: '#fef2f2', padding: 12, borderRadius: 8 }}>
            {String(this.state.error)}
          </pre>
          <button
            onClick={() => this.setState({ error: null })}
            style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}
          >
            Reset
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
