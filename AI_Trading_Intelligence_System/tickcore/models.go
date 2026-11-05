// AUTO-DOCUMENTATION: logical comments: tickcore/models.go
// Purpose: Shared data structures for the tick engine: quotes, signals, and stats.
// Execution guide: package declared first, types define the wire format shared by all files.
package main

// TickQuote is one live simulated quote pushed to subscribers.
// Deterministic simulation: seeded wander around the instrument base price.
type TickQuote struct {
	Symbol    string  `json:"symbol"`
	Name      string  `json:"name,omitempty"`
	Last      float64 `json:"last"`
	Prev      float64 `json:"prev"`
	ChangePct float64 `json:"changePct"`
	Bid       float64 `json:"bid"`
	Ask       float64 `json:"ask"`
	Volume    int64   `json:"volume"`
	TS        int64   `json:"ts"` // unix millis
}

// Signal is one actionable BUY/SELL/HOLD recommendation computed by the engine.
type Signal struct {
	Symbol     string  `json:"symbol"`
	Name       string  `json:"name,omitempty"`
	Side       string  `json:"side"` // BUY | SELL | HOLD
	Strength   float64 `json:"strength"`   // 0..1 confidence
	Score      float64 `json:"score"`      // -1..1 composite
	Price      float64 `json:"price"`
	ChangePct  float64 `json:"changePct"`
	Target     float64 `json:"target,omitempty"`
	Stop       float64 `json:"stop,omitempty"`
	Reasons    []string `json:"reasons"`
	Source     string  `json:"source"` // "go-tickcore" | "python-consensus"
	TS         int64   `json:"ts"`
}

// EngineStats reports liveness and throughput for the /stats endpoint.
type EngineStats struct {
	Symbols     int   `json:"symbols"`
	Subscribers int   `json:"subscribers"`
	TicksPushed int64 `json:"ticksPushed"`
	UptimeSec   int64 `json:"uptimeSec"`
	Version     string `json:"version"`
}
