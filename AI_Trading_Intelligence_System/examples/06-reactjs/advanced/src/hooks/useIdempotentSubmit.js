// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/hooks/useIdempotentSubmit.js
// Purpose: Submit-once semantics for a keyed payload: the first call executes
//          the job and caches the result; re-submitting the same key replays
//          the cached result instead of re-executing (exactly-once for retries).
// Important: The key must be stable across retries of the SAME logical
//            submission and different across genuinely new submissions.
import { useRef, useState } from 'react';

export default function useIdempotentSubmit(job) {
  const cacheRef = useRef(new Map());
  const [pending, setPending] = useState(false);

  async function submit(key, payload) {
    const hit = cacheRef.current.get(key);
    if (hit) return { ok: true, replayed: true, value: hit };

    setPending(true);
    try {
      const value = await job(payload);
      cacheRef.current.set(key, value);
      return { ok: true, replayed: false, value };
    } catch (error) {
      return { ok: false, error };
    } finally {
      setPending(false);
    }
  }

  return { submit, pending };
}
