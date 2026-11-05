// AUTO-DOCUMENTATION: logical comments: tickcore/universe.go
// Purpose: Bootstrap instrument metadata: fetch the authoritative board from the Python
// backend (/api/v1/broker/universe) and fall back to an embedded core board when the
// backend isn't up yet — so the engine always starts.
// Execution guide: loadUniverse tries HTTP first, then parseUniverse maps entries,
// then fallbackUniverse provides the offline seed.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"strings"
	"time"
)

// backendUniverseURL can be overridden for tests.
func backendUniverseURL() string {
	if v := os.Getenv("TICKCORE_BACKEND_URL"); v != "" {
		return v
	}
	return "http://localhost:8189/api/v1/broker/universe"
}

// loadUniverse fetches instruments from the backend, trimming to `limit` symbols.
func loadUniverse(limit int) ([]Instrument, error) {
	client := &http.Client{Timeout: 5 * time.Second}
	resp, err := client.Get(backendUniverseURL())
	if err != nil {
		return fallbackUniverse(limit), nil
	}
	defer resp.Body.Close()

	var body struct {
		Instruments []universeEntry `json:"instruments"`
	}
	if err := json.NewDecoder(resp.Body).Decode(&body); err != nil {
		return fallbackUniverse(limit), nil
	}
	insts := make([]Instrument, 0, len(body.Instruments))
	for _, e := range body.Instruments {
		if e.Symbol == "" || e.Base <= 0 {
			continue
		}
		tick := e.Tick
		if tick <= 0 {
			tick = 0.01
		}
		insts = append(insts, Instrument{
			Symbol: e.Symbol,
			Name:   e.Name,
			Base:   e.Base,
			Tick:   tick,
			Volume: e.Volume,
		})
	}
	if len(insts) == 0 {
		return fallbackUniverse(limit), nil
	}
	if len(insts) > limit {
		insts = insts[:limit]
	}
	return insts, nil
}

// parseUniverse is exported for tests.
func parseUniverse(data []byte) ([]Instrument, error) {
	var body struct {
		Instruments []universeEntry `json:"instruments"`
	}
	if err := json.Unmarshal(data, &body); err != nil {
		return nil, err
	}
	if len(body.Instruments) == 0 {
		return nil, errors.New("empty universe payload")
	}
	out := make([]Instrument, 0, len(body.Instruments))
	for _, e := range body.Instruments {
		if e.Symbol == "" || e.Base <= 0 {
			continue
		}
		out = append(out, Instrument{Symbol: e.Symbol, Name: e.Name, Base: e.Base, Tick: e.Tick, Volume: e.Volume})
	}
	return out, nil
}

// fallbackUniverse is the offline seed board used when the backend is unreachable.
func fallbackUniverse(limit int) []Instrument {
	raw := []Instrument{
		{"AAPL", "Apple Inc", 210.0, 0.01, 52_000_000},
		{"MSFT", "Microsoft Corp", 415.0, 0.01, 22_000_000},
		{"NVDA", "NVIDIA Corp", 140.0, 0.01, 210_000_000},
		{"TSLA", "Tesla Inc", 250.0, 0.01, 95_000_000},
		{"GOOGL", "Alphabet Inc", 175.0, 0.01, 28_000_000},
		{"AMZN", "Amazon.com Inc", 185.0, 0.01, 40_000_000},
		{"META", "Meta Platforms", 520.0, 0.01, 15_000_000},
		{"RELIANCE", "Reliance Industries", 2900.0, 0.05, 9_000_000},
		{"TCS", "Tata Consultancy Svcs", 3800.0, 0.05, 3_000_000},
		{"INFY", "Infosys Ltd", 1600.0, 0.05, 7_000_000},
		{"DBS", "DBS Group", 36.5, 0.01, 6_000_000},
		{"0700.HK", "Tencent Holdings", 410.0, 0.2, 18_000_000},
		{"BTC-USD", "Bitcoin", 92000.0, 0.5, 850_000},
		{"XAU", "Gold Spot", 2650.0, 0.1, 190_000},
		{"EUR-USD", "Euro / US Dollar", 1.08, 0.0001, 0},
	}
	if len(raw) > limit {
		raw = raw[:limit]
	}
	return raw
}

// silence unused warnings for fmt/strings if the fallback grows dynamic.
var _ = fmt.Sprintf
var _ = strings.ToUpper
