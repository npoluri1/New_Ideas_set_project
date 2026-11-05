// AUTO-DOCUMENTATION: logical comments: tickcore/main.go
// Purpose: High-performance tick server: simulated multi-market tick stream with WebSocket
// fanout (/ws), REST snapshot (/snapshot), health (/health) and stats (/stats).
// Runs on :9191 next to the Python backend (:8189) — the Python API proxies it so the
// frontend never talks to two origins.
// Execution guide: flag parsing → universe bootstrap → hub start → HTTP mux → ListenAndServe.
package main

import (
	"encoding/json"
	"flag"
	"log"
	"net/http"
	"strconv"
	"time"
)

var (
	addr      = flag.String("addr", ":9191", "listen address")
	tickMs    = flag.Int("tick-ms", 1000, "tick interval in milliseconds")
	universeN = flag.Int("universe", 60, "number of instruments to simulate")
)

// Universe entry — mirrors src/broker/universe.py entries the Python side exports.
type universeEntry struct {
	Symbol  string  `json:"symbol"`
	Name    string  `json:"name"`
	Base    float64 `json:"base"`
	Tick    float64 `json:"tick"`
	Volume  int64   `json:"volume"`
	Country string  `json:"country"`
}

// hub owns the simulation, the subscriber registry and the tick loop.
type hub struct {
	sim         *MarketSim
	subs        map[chan []byte]struct{}
	register    chan chan []byte
	unregister  chan chan []byte
	broadcast   chan map[string]TickQuote
	ticksPushed int64
	started     time.Time
}

func newHub(sim *MarketSim) *hub {
	return &hub{
		sim:        sim,
		subs:       make(map[chan []byte]struct{}),
		register:   make(chan chan []byte, 8),
		unregister: make(chan chan []byte, 8),
		broadcast:  make(chan map[string]TickQuote, 8),
		started:    time.Now(),
	}
}

func (h *hub) run() {
	ticker := time.NewTicker(time.Duration(*tickMs) * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case ch := <-h.register:
			h.subs[ch] = struct{}{}
		case ch := <-h.unregister:
			if _, ok := h.subs[ch]; ok {
				delete(h.subs, ch)
				close(ch)
			}
		case quotes := <-h.broadcast:
			if len(h.subs) == 0 {
				continue
			}
			frame, err := json.Marshal(map[string]any{
				"type":  "tick",
				"ts":    time.Now().UnixMilli(),
				"seq":   h.ticksPushed,
				"quotes": quotes,
			})
			if err != nil {
				continue
			}
			h.ticksPushed++
			for ch := range h.subs {
				select {
				case ch <- frame:
				default:
					// Slow subscriber: drop the frame rather than block the engine.
				}
			}
		case <-ticker.C:
			quotes := h.sim.Advance()
			select {
			case h.broadcast <- quotes:
			default:
			}
		}
	}
}

func main() {
	flag.Parse()

	insts, err := loadUniverse(*universeN)
	if err != nil {
		log.Fatalf("load universe: %v", err)
	}
	log.Printf("tickcore: %d instruments, tick=%dms, addr=%s", len(insts), *tickMs, *addr)

	sim := NewMarketSim(insts)
	h := newHub(sim)
	go h.run()

	mux := http.NewServeMux()

	// Purpose: /ws upgrades to WebSocket and streams the live tick frame every tick.
	mux.HandleFunc("/ws", func(w http.ResponseWriter, r *http.Request) {
		ws, err := upgrader.Upgrade(w, r, nil)
		if err != nil {
			return
		}
		ch := make(chan []byte, 64)
		h.register <- ch
		defer func() {
			h.unregister <- ch
			ws.Close()
		}()

		// Reader: drain client pings/messages so the connection stays healthy.
		go func() {
			for {
				if _, _, err := ws.ReadMessage(); err != nil {
					return
				}
			}
		}()

		for frame := range ch {
			if err := ws.WriteMessage(1, frame); err != nil { // 1 = TextMessage
				return
			}
		}
	})

	// Purpose: /snapshot returns the current quote board without subscribing.
	mux.HandleFunc("/snapshot", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, h.sim.Advance())
	})

	// Purpose: /signals computes fresh BUY/SELL/HOLD recommendations for the whole board.
	mux.HandleFunc("/signals", func(w http.ResponseWriter, r *http.Request) {
		quotes := h.sim.Advance()
		sigs := make([]Signal, 0, len(quotes))
		for i := range h.sim.instruments {
			in := &h.sim.instruments[i]
			st := h.sim.states[in.Symbol]
			sigs = append(sigs, ScoreSignal(in.Symbol, in.Name, st, in.Base))
		}
		writeJSON(w, map[string]any{
			"generatedAt": time.Now().UTC().Format(time.RFC3339),
			"source":      "go-tickcore",
			"count":       len(sigs),
			"signals":     sigs,
		})
	})

	// Purpose: /health liveness probe.
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, map[string]any{"ok": true, "service": "tickcore"})
	})

	// Purpose: /stats engine throughput + subscriber count.
	mux.HandleFunc("/stats", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, EngineStats{
			Symbols:     len(h.sim.instruments),
			Subscribers: len(h.subs),
			TicksPushed: h.ticksPushed,
			UptimeSec:   int64(time.Since(h.started).Seconds()),
			Version:     "1.0.0",
		})
	})

	srv := &http.Server{
		Addr:         *addr,
		Handler:      mux,
		ReadTimeout:  10 * time.Second,
		WriteTimeout: 0, // WS streams must never time out
	}
	log.Printf("tickcore listening on %s", *addr)
	if err := srv.ListenAndServe(); err != nil {
		log.Fatal(err)
	}
}

func writeJSON(w http.ResponseWriter, v any) {
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}

// atoi convenience used by loadUniverse fallbacks.
func atoi(s string) int {
	n, _ := strconv.Atoi(s)
	return n
}
