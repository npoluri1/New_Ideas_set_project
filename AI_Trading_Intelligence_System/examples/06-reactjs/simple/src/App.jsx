// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/App.jsx
// Purpose: Top-level component that composes the header, a props-driven ticker,
//          and an interactive watchlist — the classic component tree + props +
//          state + hooks + events + reconciliation demo.
// Execution guide: render <App/> from main.jsx; state changes below drive
//          React's re-render and Virtual DOM diffing.
import { useState } from 'react';
import Ticker from './components/Ticker.jsx';
import Watchlist from './components/Watchlist.jsx';

const STYLE = {
  fontFamily: 'Inter, system-ui, sans-serif',
  maxWidth: 560,
  margin: '40px auto',
  color: '#0f172a',
};

export default function App() {
  // Purpose: Lift shared state to App so Watchlist can update the ticker.
  // Important: When `symbol` changes, only components whose props changed
  //            re-render — reconciliation makes the update cheap.
  const [symbol, setSymbol] = useState('AAPL');

  return (
    <div style={STYLE}>
      <h1>React Simple — component tree</h1>
      <Ticker symbol={symbol} price={192.4} changePct={1.2} />
      <Watchlist onSelect={setSymbol} active={symbol} />
    </div>
  );
}
