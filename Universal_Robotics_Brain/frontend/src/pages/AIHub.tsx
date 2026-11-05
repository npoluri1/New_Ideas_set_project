// ──────────────────────────────────────────────────────────────────────
// AI HUB — single tabbed page covering 14 keystone AI/IT topics.
// Layout: left rail of topics · center with 3D viewport + code pane ·
// right with basics + project ideas + image gallery.
//
// Gallery: 3 reference images per topic with prev/next + thumbnails.
// Lightbox: full-screen overlay with zoom (in/out/reset/wheel),
//   drag-to-pan mode and rectangle zoom-to-region mode, keyboard nav.
// Inline images: markdown `![alt](url)` in basics opens lightbox.
// ──────────────────────────────────────────────────────────────────────
import React, { useState, useMemo, useRef, useEffect, useCallback, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Canvas } from '@react-three/fiber';
import {
  ChevronRight, ChevronLeft, Copy, Check, Image as ImageIcon, Sparkles,
  BookOpen, Lightbulb, X, ZoomIn, ZoomOut, RotateCcw, Hand, Crop,
} from 'lucide-react';
import { AI_HUB_TOPICS, AITopic, AIProject } from '../data/aiHubContent';
import { AI_HUB_SCENE_REGISTRY } from '../components/ai-hub/AIHubScenes';

// ─── lightweight syntax highlighter (unchanged) ───────────────────────
function highlightTS(code: string): { type: string; text: string }[] {
  const tokens: { type: string; text: string }[] = [];
  const re = /(\#[a-fA-F0-9]{3,8})|(["'])(?:\\.|(?!\2)[^\\])*\2|\b(import|from|def|class|return|if|else|for|while|in|is|not|and|or|async|await|with|as|try|except|raise|lambda|pass|None|True|False)\b|\b(\d+(?:\.\d+)?)\b|(#[^\n]*)|(\n)|([ \t]+)|([a-zA-Z_][a-zA-Z0-9_]*\s*\()|([a-zA-Z_][a-zA-Z0-9_]*)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(code)) !== null) {
    if (m.index > last) tokens.push({ type: 'txt', text: code.slice(last, m.index) });
    if (m[1]) tokens.push({ type: 'hex', text: m[1] });
    else if (m[2]) tokens.push({ type: 'str', text: m[2] + m[0].slice(2) });
    else if (m[3]) tokens.push({ type: 'kw', text: m[3] });
    else if (m[4]) tokens.push({ type: 'num', text: m[4] });
    else if (m[5]) tokens.push({ type: 'cmt', text: m[5] });
    else if (m[6]) tokens.push({ type: 'nl', text: m[6] });
    else if (m[7]) tokens.push({ type: 'ws', text: m[7] });
    else if (m[8]) tokens.push({ type: 'fn', text: m[8] });
    else if (m[9]) tokens.push({ type: 'id', text: m[9] });
    last = m.index + m[0].length;
  }
  if (last < code.length) tokens.push({ type: 'txt', text: code.slice(last) });
  return tokens;
}
const COLOR: Record<string, string> = {
  kw: '#a855f7', str: '#00ff88', num: '#ffd000', hex: '#ff66cc',
  cmt: '#666', fn: '#00bbff', id: '#e5e7eb', txt: '#e5e7eb',
  nl: '#e5e7eb', ws: '#e5e7eb',
};

function CodeBlock({ code, accent }: { code: string; accent: string }) {
  const tokens = useMemo(() => highlightTS(code), [code]);
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard?.writeText(code);
    setCopied(true); setTimeout(() => setCopied(false), 1200);
  };
  return (
    <div className="relative h-full overflow-hidden rounded-xl border border-cyber-900/60 bg-dark-900/85 shadow-[inset_0_0_60px_rgba(0,0,0,0.55)]">
      <div className="flex items-center justify-between px-4 py-2 border-b border-cyber-900/40 text-[10px] font-mono tracking-widest"
           style={{ background: `linear-gradient(90deg, ${accent}10, transparent)`, color: accent }}>
        <span>▶ EXAMPLE · {accent}</span>
        <button onClick={copy} className="flex items-center gap-1 text-gray-400 hover:text-white">
          {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
          <span>{copied ? 'COPIED' : 'COPY'}</span>
        </button>
      </div>
      <pre className="overflow-auto h-[calc(100%-32px)] p-4 text-[12px] leading-[1.55] font-mono whitespace-pre">
        {tokens.map((t, i) => (
          <span key={i} style={{ color: COLOR[t.type] || '#e5e7eb' }}>{t.text}</span>
        ))}
      </pre>
    </div>
  );
}

// ─── IMAGE GALLERY (right panel) ──────────────────────────────────────
// Unconventional loading: POLAROID MASONRY COLLAGE.
// All images are visible at once, arranged in a CSS-columns masonry with
// each tile rotated -4.5° to +4.5° (deterministic per index). Hover any tile
// to straighten + scale up; click any tile to open the lightbox at that index.
function ImageGallery({
  images, accent, topicTitle, onOpenLightbox,
}: {
  images: string[];
  accent: string;
  topicTitle: string;
  onOpenLightbox: (idx: number) => void;
}) {
  const [errored, setErrored] = useState<Record<number, boolean>>({});
  const list = images?.length ? images : [];
  if (!list.length) {
    return (
      <div className="relative rounded-xl border border-dashed h-32 flex items-center justify-center text-[11px] font-mono tracking-widest"
           style={{ borderColor: `${accent}55`, color: accent }}>
        <ImageIcon className="w-5 h-5 mr-2" /> NO IMAGES
      </div>
    );
  }
  // Six different aspect ratios cycled across tiles for visual rhythm.
  const ASPECTS = [
    'aspect-square',     // 1:1
    'aspect-[4/3]',      // 4:3 landscape
    'aspect-[3/4]',      // 3:4 portrait
    'aspect-[5/4]',      // 5:4
    'aspect-square',     // 1:1 again
    'aspect-[4/5]',      // 4:5 portrait
  ];
  // Deterministic pseudo-random rotation: -4.5° to +4.5° in 1.5° steps.
  const rotateFor = (i: number) => (((i * 37 + 11) % 7) - 3) * 1.5;

  return (
    <div className="space-y-2">
      {/* Header */}
      <div className="flex items-center justify-between text-[9px] font-mono tracking-widest px-0.5">
        <span style={{ color: accent }}>◆ {list.length} IMAGES · POLAROID COLLAGE</span>
        <span className="text-gray-500">CLICK ANY ↗ ZOOM</span>
      </div>

      {/* Masonry collage via CSS columns. break-inside-avoid prevents a tile
          from splitting across columns; column-fill: balance evens heights. */}
      <div className="columns-2 gap-2.5 [column-fill:_balance]">
        {list.map((src, i) => {
          const aspect = ASPECTS[i % ASPECTS.length];
          const rotation = rotateFor(i);
          return (
            <motion.button
              key={`${src}-${i}`}
              initial={{ opacity: 0, y: 16, rotate: rotation + 8 }}
              animate={{ opacity: 1, y: 0, rotate: rotation }}
              transition={{
                delay: i * 0.04,
                type: 'spring', stiffness: 100, damping: 14,
              }}
              whileHover={{
                rotate: 0, scale: 1.06, zIndex: 10,
                transition: { duration: 0.18 },
              }}
              onClick={() => onOpenLightbox(i)}
              className={`block mb-2.5 break-inside-avoid w-full ${aspect} bg-white p-1.5 pb-7 relative cursor-zoom-in`}
              style={{
                boxShadow: '0 4px 14px rgba(0,0,0,0.40), 0 0 0 1px rgba(255,255,255,0.06)',
                transformOrigin: 'center center',
              }}
              aria-label={`${topicTitle} image ${i + 1} of ${list.length}`}
            >
              <div className="w-full h-full bg-dark-900 overflow-hidden">
                {!errored[i] ? (
                  <img
                    src={src}
                    alt={`${topicTitle} ${i + 1}`}
                    loading="lazy"
                    className="w-full h-full object-cover"
                    onError={() => setErrored((e) => ({ ...e, [i]: true }))}
                  />
                ) : (
                  <div className="w-full h-full flex flex-col items-center justify-center text-[9px] font-mono text-gray-500 gap-1">
                    <ImageIcon className="w-5 h-5" />
                    <span>FAILED</span>
                  </div>
                )}
              </div>
              {/* Polaroid caption strip */}
              <div className="absolute bottom-1 left-0 right-0 text-center text-[8px] font-mono text-gray-700 pointer-events-none">
                <span style={{ color: accent }}>◆</span> {(i + 1).toString().padStart(2, '0')} / {list.length.toString().padStart(2, '0')}
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}

// ─── LIGHTBOX MODAL ───────────────────────────────────────────────────
// Full-screen image viewer with:
//   • Zoom In / Out / Reset (wheel + buttons)
//   • Drag-to-pan (default mode)
//   • Drag-rectangle zoom-to-region (toggle mode)
//   • Keyboard: Esc close, + / - zoom, 0 reset, ← / → prev/next
function LightboxModal({
  open, images, startIdx, accent, topicTitle, onClose,
}: {
  open: boolean;
  images: string[];
  startIdx: number;
  accent: string;
  topicTitle: string;
  onClose: () => void;
}) {
  const [idx, setIdx] = useState(startIdx);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [mode, setMode] = useState<'pan' | 'region'>('pan');
  const [natSize, setNatSize] = useState<{ w: number; h: number } | null>(null);

  // Drag state — pan OR selection rectangle
  const dragRef = useRef<null | {
    startX: number; startY: number;        // pointer start
    panStartX: number; panStartY: number;  // pan at drag start
    mode: 'pan' | 'region';
  }>(null);
  // True if the current pointer-down/up gesture moved enough to be a drag.
  // Reset on pointerdown, set on movement > 4px, read by onClick.
  const wasDraggedRef = useRef(false);
  const [selRect, setSelRect] = useState<null | { x: number; y: number; w: number; h: number }>(null);

  const containerRef = useRef<HTMLDivElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);

  // Reset view when image changes
  useEffect(() => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setSelRect(null);
    setNatSize(null);
  }, [idx, open]);

  // Keyboard
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      else if (e.key === '+' || e.key === '=') setZoom((z) => Math.min(8, z * 1.25));
      else if (e.key === '-' || e.key === '_') setZoom((z) => Math.max(0.5, z / 1.25));
      else if (e.key === '0') { setZoom(1); setPan({ x: 0, y: 0 }); }
      else if (e.key === 'ArrowLeft') setIdx((i) => (i - 1 + images.length) % images.length);
      else if (e.key === 'ArrowRight') setIdx((i) => (i + 1) % images.length);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, images.length, onClose]);

  // Lock body scroll when open
  useEffect(() => {
    if (open) {
      document.body.style.overflow = 'hidden';
      return () => { document.body.style.overflow = ''; };
    }
  }, [open]);

  const reset = useCallback(() => { setZoom(1); setPan({ x: 0, y: 0 }); }, []);
  const zoomIn = useCallback(() => setZoom((z) => Math.min(8, z * 1.25)), []);
  const zoomOut = useCallback(() => setZoom((z) => Math.max(0.5, z / 1.25)), []);

  // Wheel zoom — anchored on cursor position
  const onWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    const cx = e.clientX - rect.left - rect.width / 2;
    const cy = e.clientY - rect.top - rect.height / 2;
    const factor = e.deltaY > 0 ? 1 / 1.15 : 1.15;
    setZoom((z) => {
      const nz = Math.max(0.5, Math.min(8, z * factor));
      // Keep cursor point stable: pan adjusts so (cx, cy) maps to same image point
      setPan((p) => ({
        x: cx - (cx - p.x) * (nz / z),
        y: cy - (cy - p.y) * (nz / z),
      }));
      return nz;
    });
  };

  // Pointer handlers — track pan vs. region-select
  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    (e.target as Element).setPointerCapture?.(e.pointerId);
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    dragRef.current = {
      startX: sx, startY: sy,
      panStartX: pan.x, panStartY: pan.y,
      mode,
    };
    wasDraggedRef.current = false;
    if (mode === 'region') {
      setSelRect({ x: sx, y: sy, w: 0, h: 0 });
    }
  };
  const onPointerMove = (e: React.PointerEvent) => {
    const d = dragRef.current;
    if (!d) return;
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    const cx = e.clientX - rect.left;
    const cy = e.clientY - rect.top;
    const moved = Math.abs(cx - d.startX) + Math.abs(cy - d.startY);
    if (moved > 4) wasDraggedRef.current = true;
    if (d.mode === 'pan') {
      setPan({ x: d.panStartX + (cx - d.startX), y: d.panStartY + (cy - d.startY) });
    } else {
      // Region selection — clamp negative w/h
      const x = Math.min(d.startX, cx);
      const y = Math.min(d.startY, cy);
      const w = Math.abs(cx - d.startX);
      const h = Math.abs(cy - d.startY);
      setSelRect({ x, y, w, h });
    }
  };
  const onPointerUp = () => {
    const d = dragRef.current;
    dragRef.current = null;
    if (d?.mode === 'region' && selRect && selRect.w > 4 && selRect.h > 4) {
      // Zoom to selected region.
      // Image center is at viewport (vcx + currentPanX, vcy + currentPanY).
      // Selection center (cx, cy) is in viewport coords.
      // Image-space offset of selection center from image center:
      //   dx = (cx - vcx - currentPanX) / zoom   (in image pixels)
      // At newZoom, that image offset becomes dx * newZoom viewport pixels.
      // We want the image point that was at viewport (cx, cy) to appear at viewport center.
      //   new_image_center = vcx - dx * newZoom
      //   newPanX = new_image_center - vcx = (vcx - cx + currentPanX) * newZoom / zoom
      const rect = containerRef.current?.getBoundingClientRect();
      if (rect) {
        const sx = rect.width;
        const sy = rect.height;
        const fitX = sx / selRect.w;
        const fitY = sy / selRect.h;
        const newZoom = Math.max(0.5, Math.min(8, Math.min(fitX, fitY) * zoom));
        const cx = selRect.x + selRect.w / 2;
        const cy = selRect.y + selRect.h / 2;
        const vcx = sx / 2;
        const vcy = sy / 2;
        setZoom(newZoom);
        setPan((prev) => ({
          x: (vcx - cx + prev.x) * (newZoom / zoom),
          y: (vcy - cy + prev.y) * (newZoom / zoom),
        }));
      }
    }
    setSelRect(null);
  };

  if (!open) return null;
  const cur = images[idx] || '';
  const ext = (cur.split('.').pop() || '').toUpperCase();

  return (
    <AnimatePresence>
      <motion.div
        key="lb-bg"
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        className="fixed inset-0 z-[200] bg-black/95 backdrop-blur-md flex flex-col"
      >
        {/* TOP CONTROL BAR */}
        <div className="flex items-center justify-between px-4 py-2 border-b border-white/10 bg-black/40">
          <div className="flex items-center gap-3 min-w-0">
            <span className="text-[10px] font-mono tracking-widest text-white/80 truncate">
              ◆ {topicTitle.toUpperCase()}
            </span>
            <span className="text-[9px] font-mono text-white/50">
              {idx + 1}/{images.length} · .{ext}
            </span>
          </div>

          <div className="flex items-center gap-1">
            {/* Mode toggle */}
            <button
              onClick={() => setMode((m) => m === 'pan' ? 'region' : 'pan')}
              className={`flex items-center gap-1.5 px-2 py-1 rounded text-[10px] font-mono tracking-widest transition ${
                mode === 'pan' ? 'bg-white/10 text-white' : 'bg-neon-orange/30 text-neon-orange'
              }`}
              aria-label={`Switch to ${mode === 'pan' ? 'zoom-region' : 'pan'} mode`}
            >
              {mode === 'pan' ? <Hand className="w-3 h-3" /> : <Crop className="w-3 h-3" />}
              {mode === 'pan' ? 'PAN' : 'ZOOM REGION'}
            </button>

            <div className="w-px h-5 bg-white/15 mx-1" />

            <button onClick={zoomOut} aria-label="Zoom out"
                    className="w-8 h-8 rounded bg-white/8 hover:bg-white/15 flex items-center justify-center text-white">
              <ZoomOut className="w-4 h-4" />
            </button>
            <span className="text-[10px] font-mono text-white/80 min-w-[44px] text-center tabular-nums">
              {Math.round(zoom * 100)}%
            </span>
            <button onClick={zoomIn} aria-label="Zoom in"
                    className="w-8 h-8 rounded bg-white/8 hover:bg-white/15 flex items-center justify-center text-white">
              <ZoomIn className="w-4 h-4" />
            </button>
            <button onClick={reset} aria-label="Reset zoom"
                    className="w-8 h-8 rounded bg-white/8 hover:bg-white/15 flex items-center justify-center text-white ml-1">
              <RotateCcw className="w-4 h-4" />
            </button>

            <div className="w-px h-5 bg-white/15 mx-1" />

            {/* Prev / Next */}
            {images.length > 1 && (
              <>
                <button onClick={() => setIdx((i) => (i - 1 + images.length) % images.length)}
                        aria-label="Previous image"
                        className="w-8 h-8 rounded bg-white/8 hover:bg-white/15 flex items-center justify-center text-white">
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button onClick={() => setIdx((i) => (i + 1) % images.length)}
                        aria-label="Next image"
                        className="w-8 h-8 rounded bg-white/8 hover:bg-white/15 flex items-center justify-center text-white">
                  <ChevronRight className="w-4 h-4" />
                </button>
              </>
            )}

            <button onClick={onClose} aria-label="Close lightbox"
                    className="w-8 h-8 rounded bg-white/8 hover:bg-red-500/40 flex items-center justify-center text-white ml-1">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* IMAGE STAGE */}
        <div
          ref={containerRef}
          className="flex-1 relative overflow-hidden select-none"
          style={{
            cursor: mode === 'region' ? 'crosshair' : (zoom > 1 ? 'grab' : 'zoom-in'),
          }}
          onWheel={onWheel}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
          onClick={(e) => {
            // Click-to-advance only fires when the current gesture was a click,
            // not a drag. We track drag-vs-click via wasDraggedRef (set during
            // onPointerMove when movement exceeds 4px; reset on each pointerdown).
            const tag = (e.target as HTMLElement).tagName;
            if (tag === 'IMG') return;
            if (mode === 'region' || zoom > 1) return;
            if (wasDraggedRef.current) return;
            setIdx((i) => (i + 1) % images.length);
          }}
        >
          <img
            ref={imgRef}
            src={cur}
            alt={`${topicTitle} ${idx + 1}`}
            draggable={false}
            onLoad={(e) => {
              const el = e.currentTarget;
              setNatSize({ w: el.naturalWidth, h: el.naturalHeight });
            }}
            className="absolute top-1/2 left-1/2 max-w-none transition-transform"
            style={{
              transform: `translate(calc(-50% + ${pan.x}px), calc(-50% + ${pan.y}px)) scale(${zoom})`,
              transformOrigin: 'center center',
              maxHeight: '100%',
              maxWidth: '100%',
              objectFit: 'contain',
            }}
          />

          {/* Selection rectangle overlay (only when drawing in region mode) */}
          {selRect && (
            <div
              className="absolute pointer-events-none border-2 border-dashed"
              style={{
                left: selRect.x, top: selRect.y,
                width: selRect.w, height: selRect.h,
                borderColor: accent,
                background: `${accent}22`,
              }}
            />
          )}

          {/* Mode hint */}
          <div className="absolute bottom-3 left-3 px-2 py-1 rounded bg-black/60 text-[9px] font-mono tracking-widest text-white/70">
            {mode === 'pan' ? (
              <>✦ DRAG TO PAN · WHEEL TO ZOOM · CLICK TO ADVANCE</>
            ) : (
              <>✦ DRAG A RECTANGLE TO ZOOM INTO THAT REGION</>
            )}
          </div>

          {/* Natural size badge */}
          {natSize && (
            <div className="absolute bottom-3 right-3 px-2 py-1 rounded bg-black/60 text-[9px] font-mono text-white/50 tabular-nums">
              {natSize.w}×{natSize.h}
            </div>
          )}

          {/* Large on-image prev/next chevrons — hidden during region-zoom mode
              to avoid conflicting with rectangle drawing. Visible at all zoom
              levels when in pan mode. stopPropagation prevents the container's
              click-to-advance handler from also firing. */}
          {mode === 'pan' && images.length > 1 && (
            <>
              <button
                onClick={(e) => { e.stopPropagation(); setIdx((i) => (i - 1 + images.length) % images.length); }}
                onPointerDown={(e) => e.stopPropagation()}
                aria-label="Previous image"
                className="absolute top-1/2 -translate-y-1/2 left-3 w-12 h-12 rounded-full bg-black/55 hover:bg-black/85 backdrop-blur-md border border-white/20 flex items-center justify-center text-white transition-all hover:scale-110 z-10 shadow-[0_4px_24px_rgba(0,0,0,0.55)]"
              >
                <ChevronLeft className="w-7 h-7" />
              </button>
              <button
                onClick={(e) => { e.stopPropagation(); setIdx((i) => (i + 1) % images.length); }}
                onPointerDown={(e) => e.stopPropagation()}
                aria-label="Next image"
                className="absolute top-1/2 -translate-y-1/2 right-3 w-12 h-12 rounded-full bg-black/55 hover:bg-black/85 backdrop-blur-md border border-white/20 flex items-center justify-center text-white transition-all hover:scale-110 z-10 shadow-[0_4px_24px_rgba(0,0,0,0.55)]"
              >
                <ChevronRight className="w-7 h-7" />
              </button>
            </>
          )}
        </div>
      </motion.div>
    </AnimatePresence>
  );
}

// ─── INLINE IMAGE RENDERING ──────────────────────────────────────────
// Markdown syntax `![alt](url)` becomes a clickable thumbnail that
// opens the LightboxModal with that URL added to the active gallery.
// Caller passes `openLightbox(images, startIdx)` to wire the open action.
function ProjectCard({ p, accent }: { p: AIProject; accent: string }) {
  const diffColors: Record<string, string> = {
    beginner: '#00ff88', intermediate: '#ffd000', advanced: '#ff3366',
  };
  return (
    <motion.div
      whileHover={{ y: -2, boxShadow: `0 0 24px ${accent}44` }}
      className="p-3 rounded-lg bg-dark-700/55 border border-cyber-900/40 transition-all"
      style={{ borderLeft: `3px solid ${accent}` }}
    >
      <div className="flex items-center justify-between mb-1">
        <span className="text-[12px] font-semibold text-white">{p.title}</span>
        <span className="text-[9px] font-mono px-1.5 py-0.5 rounded uppercase tracking-wider"
              style={{ background: `${diffColors[p.difficulty]}22`, color: diffColors[p.difficulty] }}>
          {p.difficulty}
        </span>
      </div>
      <p className="text-[11px] text-gray-400 leading-relaxed">{p.desc}</p>
    </motion.div>
  );
}

// ─── MAIN PAGE ───────────────────────────────────────────────────────
export default function AIHub() {
  const [activeId, setActiveId] = useState<string>(AI_HUB_TOPICS[0].id);
  const active: AITopic = useMemo(
    () => AI_HUB_TOPICS.find((t) => t.id === activeId) || AI_HUB_TOPICS[0],
    [activeId]
  );
  const SceneComp = AI_HUB_SCENE_REGISTRY[active.sceneKey] || AI_HUB_SCENE_REGISTRY.ai;

  // Lightbox state — shared with inline image renderer
  const [lightbox, setLightbox] = useState<{ open: boolean; idx: number; images?: string[] }>({
    open: false, idx: 0,
  });
  const openLightbox = useCallback((idx: number, extraImages?: string[]) => {
    const imgs = extraImages && extraImages.length
      ? [...active.images, ...extraImages.filter((u) => !active.images.includes(u))]
      : active.images;
    setLightbox({ open: true, idx, images: imgs });
  }, [active.images]);
  const closeLightbox = useCallback(() => setLightbox((s) => ({ ...s, open: false })), []);

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col bg-dark-900 text-gray-200 font-sans overflow-hidden">
      {/* HEADER */}
      <motion.div
        initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
        className="px-6 py-4 flex items-center justify-between border-b border-cyber-900/50 bg-gradient-to-r from-dark-800 via-dark-900 to-dark-800"
      >
        <div>
          <div className="text-[10px] font-mono tracking-widest text-neon-purple/70">◆ LEARNING HUB · 14 KEYSTONE TOPICS · 3D ANIMATED</div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2 mt-1">
            <Sparkles className="w-6 h-6 text-neon-green" />
            Universal AI / IT Master Hub
          </h1>
          <p className="text-[11px] text-gray-500 mt-1 font-mono">
            3D concepts · code snippets · 3 reference images per topic · click any image to zoom · project ideas
          </p>
        </div>
        <div className="flex items-center gap-2 text-[10px] font-mono text-gray-500">
          <span>UPDATED · {new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })}</span>
        </div>
      </motion.div>

      {/* 3-COLUMN TV-CONTROL-ROOM LAYOUT */}
      <div className="flex-1 flex overflow-hidden">
        {/* LEFT — vertical topic rail */}
        <aside className="w-64 border-r border-cyber-900/50 bg-dark-800/80 overflow-y-auto p-3 space-y-1.5 shrink-0">
          <div className="text-[9px] font-mono tracking-widest text-cyber-400/70 px-2 pb-1">◆ TOPICS</div>
          {AI_HUB_TOPICS.map((t, i) => {
            const Icon = t.icon;
            const isActive = t.id === activeId;
            return (
              <motion.button
                key={t.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.025 }}
                onClick={() => setActiveId(t.id)}
                className={`w-full text-left rounded-lg px-3 py-2.5 flex items-start gap-2.5 group transition-all duration-200 border ${
                  isActive
                    ? 'bg-dark-700/70 shadow-[inset_4px_0_18px_rgba(0,212,255,0.18)] border-l-2'
                    : 'border-transparent hover:bg-dark-700/40 hover:shadow-[inset_3px_0_10px_rgba(0,255,136,0.10)]'
                }`}
                style={isActive ? { borderLeftColor: t.accentColor, borderLeftWidth: 3 } : undefined}
              >
                <div
                  className="w-7 h-7 rounded-md flex items-center justify-center shrink-0 mt-0.5 transition-all"
                  style={{
                    background: isActive ? `${t.accentColor}33` : 'rgba(255,255,255,0.04)',
                    color: isActive ? t.accentColor : '#9ca3af',
                    boxShadow: isActive ? `0 0 18px ${t.accentColor}55` : 'none',
                  }}
                >
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className={`text-[12px] font-semibold ${isActive ? 'text-white' : 'text-gray-300'} truncate`}>
                      {String(i + 1).padStart(2, '0')} · {t.title}
                    </span>
                    {isActive && <ChevronRight className="w-3 h-3 shrink-0" style={{ color: t.accentColor }} />}
                  </div>
                  <div className="flex items-center gap-1 mt-1 flex-wrap">
                    {t.tags.slice(0, 3).map((tag) => (
                      <span key={tag} className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-dark-700 text-gray-500">
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
              </motion.button>
            );
          })}
        </aside>

        {/* CENTER — 3D viewport (top) + code snippet (bottom) */}
        <main className="flex-1 flex flex-col overflow-hidden min-w-0">
          {/* 3D scene viewport — takes ~58% of vertical */}
          <div className="relative flex-[0_0_58%] overflow-hidden p-3">
            <AnimatePresence mode="wait">
              <motion.div
                key={active.id + '-scene'}
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.96 }}
                transition={{ duration: 0.45 }}
                className="relative w-full h-full rounded-xl border border-cyber-900/50 overflow-hidden bg-dark-900/80"
                style={{
                  boxShadow: `0 0 60px ${active.accentColor}33, inset 0 0 30px ${active.accentColor}11`,
                }}
              >
                {/* corner brackets */}
                {[
                  { pos: 'top-2 left-2', edge: 'border-l-2 border-t-2' },
                  { pos: 'top-2 right-2', edge: 'border-r-2 border-t-2' },
                  { pos: 'bottom-2 left-2', edge: 'border-l-2 border-b-2' },
                  { pos: 'bottom-2 right-2', edge: 'border-r-2 border-b-2' },
                ].map((b, i) => (
                  <span
                    key={i}
                    className={`absolute ${b.pos} w-5 h-5 ${b.edge}`}
                    style={{ borderColor: active.accentColor, opacity: 0.55 }}
                  />
                ))}
                {/* crosshair overlay */}
                <div className="absolute inset-0 pointer-events-none flex items-center justify-center opacity-25">
                  <div className="w-px h-8" style={{ background: active.accentColor }} />
                  <div className="absolute w-8 h-px" style={{ background: active.accentColor }} />
                </div>
                <Canvas
                  dpr={[0.6, 1]}
                  camera={{ position: [0, 0, 6], fov: 50 }}
                  gl={{ alpha: true, antialias: true, powerPreference: 'low-power' }}
                >
                  <ambientLight intensity={0.55} />
                  <directionalLight position={[5, 5, 5]} intensity={0.7} />
                  <directionalLight position={[-5, -3, -3]} intensity={0.4} color={active.accentColor} />
                  <Suspense fallback={null}>
                    <SceneComp color={active.accentColor} />
                  </Suspense>
                </Canvas>
                {/* HUD label */}
                <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between text-[10px] font-mono tracking-widest"
                     style={{ color: active.accentColor }}>
                  <span>◆ 3D · {active.sceneKey.toUpperCase()}</span>
                  <span>SUBJECT · {active.title.toUpperCase()}</span>
                </div>
                {/* top-right scene index */}
                <div className="absolute top-3 right-3 text-[10px] font-mono text-gray-400">
                  {sceneIndex(active.id)} / 14
                </div>
              </motion.div>
            </AnimatePresence>
          </div>

          {/* Code snippet pane — ~42% of vertical */}
          <div className="relative flex-1 overflow-hidden p-3 pt-0">
            <AnimatePresence mode="wait">
              <motion.div
                key={active.id + '-code'}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.4 }}
                className="h-full"
              >
                <CodeBlock code={active.codeSnippet} accent={active.accentColor} />
              </motion.div>
            </AnimatePresence>
          </div>
        </main>

        {/* RIGHT — header + image gallery + basics + projects */}
        <aside className="w-[360px] border-l border-cyber-900/50 bg-dark-800/80 overflow-y-auto p-4 space-y-4 shrink-0">
          <AnimatePresence mode="wait">
            <motion.div
              key={active.id + '-content'}
              initial={{ opacity: 0, x: 14 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.4 }}
              className="space-y-4"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0"
                     style={{ background: `${active.accentColor}22`, color: active.accentColor, boxShadow: `0 0 18px ${active.accentColor}33` }}>
                  <active.icon className="w-5 h-5" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-lg font-bold text-white truncate">{active.title}</h2>
                  <div className="text-[9px] font-mono text-gray-500 tracking-widest">
                    ID · {active.id.toUpperCase()} · SCENE · {active.sceneKey.toUpperCase()}
                  </div>
                </div>
              </div>

              <ImageGallery
                images={active.images}
                accent={active.accentColor}
                topicTitle={active.title}
                onOpenLightbox={(i) => openLightbox(i)}
              />

              <section className="space-y-2">
                <div className="flex items-center gap-2 text-cyber-400 text-[10px] font-mono tracking-widest">
                  <BookOpen className="w-3 h-3" /> BASICS · INTERNALS
                </div>
                <div className="text-[12.5px] leading-relaxed text-gray-300 space-y-2 whitespace-pre-line">
                  {renderBasics(active.basics, active.accentColor, active.images, active.title, openLightbox)}
                </div>
              </section>

              <section className="space-y-2">
                <div className="flex items-center gap-2 text-neon-orange text-[10px] font-mono tracking-widest">
                  <Lightbulb className="w-3 h-3" /> PROJECT IDEAS · {active.projects.length}
                </div>
                <div className="space-y-2">
                  {active.projects.map((p, i) => (
                    <ProjectCard key={i} p={p} accent={active.accentColor} />
                  ))}
                </div>
              </section>
            </motion.div>
          </AnimatePresence>
        </aside>
      </div>

      {/* LIGHTBOX MODAL — global, mounted once */}
      <LightboxModal
        open={lightbox.open}
        images={lightbox.images || active.images}
        startIdx={lightbox.idx}
        accent={active.accentColor}
        topicTitle={active.title}
        onClose={closeLightbox}
      />
    </div>
  );
}

// ─── HELPERS ─────────────────────────────────────────────────────────
// Render basics content with support for:
//   - **bold**         → <strong>
//   - `code`           → <code> pill
//   - ![alt](url)      → clickable thumbnail that opens lightbox
//   - "•" bullets      → styled bullet
function renderBasics(
  text: string,
  accent: string,
  topicImages: string[],
  topicTitle: string,
  openLightbox: (idx: number, extras?: string[]) => void,
): React.ReactNode[] {
  return text.split('\n').map((line, idx) => {
    // Inline image on its own line: ![alt](url)
    const imgMatch = line.trim().match(/^!\[([^\]]*)\]\(([^)]+)\)\s*$/);
    if (imgMatch) {
      const [, alt, src] = imgMatch;
      const imageIdx = topicImages.findIndex((u) => u === src);
      return (
        <button
          key={`img-${idx}`}
          onClick={() => openLightbox(imageIdx >= 0 ? imageIdx : 0, [src])}
          className="block w-full my-2 rounded-lg overflow-hidden border border-cyber-900/40 hover:border-cyber-400/60 transition-all group"
        >
          <div className="relative">
            <img
              src={src}
              alt={alt || 'inline reference'}
              loading="lazy"
              className="w-full h-32 object-cover transition-transform duration-500 group-hover:scale-105"
            />
            <div className="absolute bottom-1 right-1 px-1.5 py-0.5 rounded bg-black/70 text-[8px] font-mono tracking-widest text-white/80 opacity-0 group-hover:opacity-100 transition-opacity">
              CLICK ↗ ZOOM
            </div>
            {alt && (
              <div className="absolute bottom-0 inset-x-0 px-2 py-1 text-[9px] font-mono tracking-widest text-white/90"
                   style={{ background: 'linear-gradient(to top, rgba(0,0,0,0.85), transparent)' }}>
                ◆ {alt}
              </div>
            )}
          </div>
        </button>
      );
    }
    if (line.startsWith('•')) {
      return (
        <div key={idx} className="flex gap-2 pl-1">
          <span style={{ color: accent }}>▸</span>
          <span>{renderInline(line.replace(/^•\s*/, ''))}</span>
        </div>
      );
    }
    return <p key={idx}>{renderInline(line)}</p>;
  });
}

function renderInline(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  const re = /\*\*([^*]+)\*\*/g;
  let last = 0; let m: RegExpExecArray | null;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    parts.push(<strong key={m.index} className="text-cyber-400">{m[1]}</strong>);
    last = m.index + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  // Also render `code` backticks
  const flat: React.ReactNode[] = [];
  parts.forEach((p, i) => {
    if (typeof p === 'string') {
      const subRe = /`([^`]+)`/g;
      let li = 0; let mm: RegExpExecArray | null;
      while ((mm = subRe.exec(p)) !== null) {
        if (mm.index > li) flat.push(p.slice(li, mm.index));
        flat.push(<code key={`c${i}-${mm.index}`} className="px-1 py-0.5 rounded bg-dark-700 text-neon-green font-mono text-[11.5px]">{mm[1]}</code>);
        li = mm.index + mm[0].length;
      }
      if (li < p.length) flat.push(p.slice(li));
    } else flat.push(p);
  });
  return flat;
}

function sceneIndex(id: string): number {
  return AI_HUB_TOPICS.findIndex((t) => t.id === id) + 1;
}