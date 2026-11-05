// AUTO-DOCUMENTATION: logical comments: tickcore/ws.go
// Purpose: Minimal RFC 6455 WebSocket server-side implementation (upgrade + framed writes)
// using only the standard library — no external Go modules needed, so the engine builds
// offline with zero downloads.
// Execution guide: upgrader variable first, then Upgrade (HTTP → WS handshake) and the
// frame writer helpers used by main.go's /ws handler.
package main

import (
	"bufio"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"errors"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
)

const wsGUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

// wsConn wraps a net.Conn with a write lock so the hub writer and the reader-drain
// goroutine never interleave frames.
type wsConn struct {
	conn net.Conn
	mu   sync.Mutex
}

// upgrader is the zero-config upgrade entry point used by /ws.
var upgrader = wsUpgrader{}

type wsUpgrader struct{}

// Upgrade performs the RFC 6455 handshake and returns a framed connection.
func (wsUpgrader) Upgrade(w http.ResponseWriter, r *http.Request, _ any) (*wsConn, error) {
	if !strings.EqualFold(r.Header.Get("Upgrade"), "websocket") ||
		!strings.Contains(strings.ToLower(r.Header.Get("Connection")), "upgrade") {
		http.Error(w, "expected websocket upgrade", http.StatusBadRequest)
		return nil, errors.New("not a websocket request")
	}

	key := r.Header.Get("Sec-WebSocket-Key")
	if key == "" {
		http.Error(w, "missing Sec-WebSocket-Key", http.StatusBadRequest)
		return nil, errors.New("missing key")
	}

	hj, ok := w.(http.Hijacker)
	if !ok {
		http.Error(w, "hijack unsupported", http.StatusInternalServerError)
		return nil, errors.New("hijack unsupported")
	}
	conn, rw, err := hj.Hijack()
	if err != nil {
		return nil, err
	}

	accept := computeAccept(key)
	resp := "HTTP/1.1 101 Switching Protocols\r\n" +
		"Upgrade: websocket\r\n" +
		"Connection: Upgrade\r\n" +
		"Sec-WebSocket-Accept: " + accept + "\r\n\r\n"
	if _, err := conn.Write([]byte(resp)); err != nil {
		conn.Close()
		return nil, err
	}
	_ = rw // buffered reader reserved for future control-frame reads

	return &wsConn{conn: conn}, nil
}

// computeAccept derives Sec-WebSocket-Accept per RFC 6455 §4.2.2.
func computeAccept(key string) string {
	h := sha1.New()
	h.Write([]byte(key + wsGUID))
	return base64.StdEncoding.EncodeToString(h.Sum(nil))
}

// WriteMessage writes one text or binary frame (opcode 1 = text, 2 = binary).
func (c *wsConn) WriteMessage(opcode int, payload []byte) error {
	c.mu.Lock()
	defer c.mu.Unlock()

	var hdr [14]byte
	hdr[0] = 0x80 | byte(opcode) // FIN + opcode
	n := len(payload)
	idx := 2
	switch {
	case n < 126:
		hdr[1] = byte(n)
	case n <= 0xFFFF:
		hdr[1] = 126
		binary.BigEndian.PutUint16(hdr[2:], uint16(n))
		idx = 4
	default:
		hdr[1] = 127
		binary.BigEndian.PutUint64(hdr[2:], uint64(n))
		idx = 10
	}
	if _, err := c.conn.Write(hdr[:idx]); err != nil {
		return err
	}
	if _, err := c.conn.Write(payload); err != nil {
		return err
	}
	return nil
}

// ReadMessage reads one client frame. Server frames are never masked; client frames are —
// we unmask and return the payload, ignoring control-frame semantics beyond close/ping.
func (c *wsConn) ReadMessage() (int, []byte, error) {
	var hdr [2]byte
	if _, err := io.ReadFull(c.conn, hdr[:]); err != nil {
		return 0, nil, err
	}
	opcode := hdr[0] & 0x0F
	masked := hdr[1]&0x80 != 0
	length := uint64(hdr[1] & 0x7F)

	switch length {
	case 126:
		var ext [2]byte
		if _, err := io.ReadFull(c.conn, ext[:]); err != nil {
			return 0, nil, err
		}
		length = uint64(binary.BigEndian.Uint16(ext[:]))
	case 127:
		var ext [8]byte
		if _, err := io.ReadFull(c.conn, ext[:]); err != nil {
			return 0, nil, err
		}
		length = uint64(binary.BigEndian.Uint64(ext[:]))
	}

	var mask [4]byte
	if masked {
		if _, err := io.ReadFull(c.conn, mask[:]); err != nil {
			return 0, nil, err
		}
	}

	payload := make([]byte, length)
	if _, err := io.ReadFull(c.conn, payload); err != nil {
		return 0, nil, err
	}
	if masked {
		for i := range payload {
			payload[i] ^= mask[i%4]
		}
	}

	switch opcode {
	case 8: // close
		_ = c.writeControl(8, nil)
		return int(opcode), payload, io.EOF
	case 9: // ping → pong
		_ = c.writeControl(10, payload)
		return int(opcode), payload, nil
	default:
		return int(opcode), payload, nil
	}
}

// writeControl sends an unmasked control frame (pong/close) from the server side.
func (c *wsConn) writeControl(opcode byte, payload []byte) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	hdr := []byte{0x80 | opcode, byte(len(payload))}
	if _, err := c.conn.Write(hdr); err != nil {
		return err
	}
	if len(payload) > 0 {
		_, err := c.conn.Write(payload)
		return err
	}
	return nil
}

// Close terminates the underlying TCP connection.
func (c *wsConn) Close() error { return c.conn.Close() }

// ensure bufio import is used if the reserved reader is wired later.
var _ = bufio.NewReader
