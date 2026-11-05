// AUTO-DOCUMENTATION: logical comments: tickcore/market.go
// Purpose: In-memory market simulation + signal math: seeded price wander, RSI(14),
// momentum lookbacks, and composite BUY/SELL/HOLD scoring. Zero allocations in the hot
// path beyond the quote map built per tick batch.
// Execution guide: package first, then deterministic hash/noise helpers, then the
// MarketSim state machine and its scoring functions.
package main

import (
	"fmt"
	"math"
	"time"
)

// Instrument is the static metadata the engine needs per symbol.
type Instrument struct {
	Symbol string
	Name   string
	Base   float64 // anchor price
	Tick   float64 // min price increment
	Volume int64
}

// priceState is the mutable per-symbol simulation state.
type priceState struct {
	last   float64
	prev   float64
	mom3   float64 // momentum over last 3 ticks (pct)
	mom10  float64 // momentum over last 10 ticks (pct)
	rsi    float64
	history []float64
}

// MarketSim holds all symbols and advances them one tick per call.
// The wander is deterministic per (symbol, tickIndex): same inputs → same prices,
// so restarts and tests reproduce the same tape.
type MarketSim struct {
	instruments []Instrument
	states      map[string]*priceState
	tickIndex   int64
}

// fnv1a is a tiny deterministic hash — same role as hash32 in the Python engine.
func fnv1a(s string) uint32 {
	var h uint32 = 2166136261
	for i := 0; i < len(s); i++ {
		h ^= uint32(s[i])
		h *= 16777619
	}
	return h
}

// noise maps a hash to [-1, 1).
func noise(seed uint32) float64 {
	return float64(seed%2000)/1000.0 - 1.0
}

// NewMarketSim seeds the per-symbol state from instrument base prices.
func NewMarketSim(insts []Instrument) *MarketSim {
	m := &MarketSim{
		instruments: insts,
		states:      make(map[string]*priceState, len(insts)),
	}
	for _, in := range insts {
		h := fnv1a(in.Symbol)
		drift := float64(h%1300)/1000.0 - 0.25 // matches Python engine bias
		start := in.Base * (1.0 + drift/100.0)
		m.states[in.Symbol] = &priceState{
			last:    start,
			prev:    in.Base,
			rsi:     50.0,
			history: make([]float64, 0, 64),
		}
	}
	return m
}

// Advance moves every symbol one tick forward and returns the fresh quotes.
// Volatility scales with price tier so a $90k crypto chart doesn't look like a $35 bank.
func (m *MarketSim) Advance() map[string]TickQuote {
	m.tickIndex++
	now := time.Now().UnixMilli()
	out := make(map[string]TickQuote, len(m.instruments))

	for i := range m.instruments {
		in := &m.instruments[i]
		st := m.states[in.Symbol]

		// Deterministic per-tick noise + a slow trend component.
		n := noise(fnv1a(fmt.Sprintf("%s:%d", in.Symbol, m.tickIndex)))
		trend := noise(fnv1a(fmt.Sprintf("trend:%s:%d", in.Symbol, m.tickIndex/20))) * 0.0004

		// Mean reversion toward base keeps the walk bounded long-run.
		revert := (in.Base - st.last) / in.Base * 0.002

		vol := 0.0012
		if in.Base > 10000 {
			vol = 0.0035
		} else if in.Base > 1000 {
			vol = 0.0022
		}
		stepPct := n*vol + trend + revert
		st.last = math.Max(in.Tick, st.last*(1.0+stepPct))

		st.history = append(st.history, st.last)
		if len(st.history) > 64 {
			st.history = st.history[1:]
		}

		// Momentum lookbacks
		st.mom3 = pctChange(st.history, 3)
		st.mom10 = pctChange(st.history, 10)

		// RSI(14) on the tick series
		st.rsi = rsi14(st.history)

		bidAsk := st.last * 0.0002
		out[in.Symbol] = TickQuote{
			Symbol:    in.Symbol,
			Name:      in.Name,
			Last:      round2(st.last),
			Prev:      round2(st.prev),
			ChangePct: round2((st.last/st.prev - 1) * 100),
			Bid:       round2(st.last - bidAsk),
			Ask:       round2(st.last + bidAsk),
			Volume:    in.Volume + int64(m.tickIndex)*7,
			TS:        now,
		}
		st.prev = st.last
	}
	return out
}

// pctChange returns % change over the last `lookback` points of history.
func pctChange(hist []float64, lookback int) float64 {
	if len(hist) < lookback+1 {
		return 0
	}
	old := hist[len(hist)-1-lookback]
	if old == 0 {
		return 0
	}
	return (hist[len(hist)-1]/old - 1) * 100
}

// rsi14 computes Wilder-style RSI over the available history (needs ≥ 15 points to be meaningful).
func rsi14(hist []float64) float64 {
	n := len(hist)
	if n < 15 {
		return 50
	}
	var gains, losses float64
	for i := n - 14; i < n; i++ {
		d := hist[i] - hist[i-1]
		if d > 0 {
			gains += d
		} else {
			losses -= d
		}
	}
	if losses == 0 {
		return 100
	}
	rs := gains / losses
	return 100 - 100/(1+rs)
}

// ScoreSignal blends momentum + RSI + reversion distance into a composite
// -1..1 score: > 0.15 → BUY, < -0.15 → SELL, else HOLD.
func ScoreSignal(sym string, name string, st *priceState, base float64) Signal {
	score := 0.0
	reasons := []string{}

	// Momentum component (dominant weight): the classic broker screen signal.
	if st.mom10 > 0.15 {
		score += 0.4
		reasons = append(reasons, fmt.Sprintf("10-tick momentum +%.2f%%", st.mom10))
	} else if st.mom10 < -0.15 {
		score -= 0.4
		reasons = append(reasons, fmt.Sprintf("10-tick momentum %.2f%%", st.mom10))
	}
	if st.mom3 > 0.05 {
		score += 0.15
		reasons = append(reasons, "short-term thrust")
	} else if st.mom3 < -0.05 {
		score -= 0.15
		reasons = append(reasons, "short-term weakness")
	}

	// RSI mean-reversion component: overbought trims a BUY, oversold boosts it.
	switch {
	case st.rsi >= 70:
		score -= 0.2
		reasons = append(reasons, fmt.Sprintf("RSI %.0f overbought", st.rsi))
	case st.rsi <= 30:
		score += 0.25
		reasons = append(reasons, fmt.Sprintf("RSI %.0f oversold", st.rsi))
	case st.rsi > 55:
		score += 0.1
		reasons = append(reasons, fmt.Sprintf("RSI %.0f bullish zone", st.rsi))
	case st.rsi < 45:
		score -= 0.1
		reasons = append(reasons, fmt.Sprintf("RSI %.0f bearish zone", st.rsi))
	}

	// Distance-from-anchor: deep below base = value pull, far above = stretched.
	dist := (st.last - base) / base * 100
	if dist < -3 {
		score += 0.15
		reasons = append(reasons, fmt.Sprintf("%.1f%% below anchor (value zone)", dist))
	} else if dist > 5 {
		score -= 0.15
		reasons = append(reasons, fmt.Sprintf("%.1f%% above anchor (stretched)", dist))
	}

	score = math.Max(-1, math.Min(1, score))
	side := "HOLD"
	if score >= 0.15 {
		side = "BUY"
	} else if score <= -0.15 {
		side = "SELL"
	}

	sig := Signal{
		Symbol:   sym,
		Name:     name,
		Side:     side,
		Score:    round2(score),
		Strength: round2(math.Abs(score)),
		Price:    round2(st.last),
		Reasons:  reasons,
		Source:   "go-tickcore",
		TS:       time.Now().UnixMilli(),
	}
	if side == "BUY" {
		sig.Target = round2(st.last * 1.04)
		sig.Stop = round2(st.last * 0.97)
	} else if side == "SELL" {
		sig.Target = round2(st.last * 0.96)
		sig.Stop = round2(st.last * 1.03)
	}
	return sig
}

func round2(x float64) float64 {
	return math.Round(x*100) / 100
}
