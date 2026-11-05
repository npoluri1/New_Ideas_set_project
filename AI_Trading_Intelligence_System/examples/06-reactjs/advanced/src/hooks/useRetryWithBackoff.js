// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/hooks/useRetryWithBackoff.js
// Purpose: Resilient async runner: retries a job up to maxAttempts with
//          exponential backoff + jitter, returning { ok, value, error, attempt }.
// Important: Only transient failures should be retried; permanent errors abort
//            immediately so the caller can surface them to the user.
import { useRef, useState } from 'react';

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export default function useRetryWithBackoff({ maxAttempts = 4, baseMs = 300 }) {
  const [attempt, setAttempt] = useState(0);
  const runningRef = useRef(false);

  // Purpose: Run `job(attemptNumber)` with backoff; returns a result object.
  async function run(job) {
    if (runningRef.current) return { ok: false, error: new Error('already running') };
    runningRef.current = true;
    let lastError;
    for (let i = 1; i <= maxAttempts; i += 1) {
      setAttempt(i);
      try {
        const value = await job(i);
        runningRef.current = false;
        setAttempt(0);
        return { ok: true, value, attempt: i };
      } catch (err) {
        lastError = err;
        if (!err.transient) break;
        if (i < maxAttempts) {
          // Purpose: Exponential backoff with jitter avoids thundering herds.
          await sleep(baseMs * 2 ** (i - 1) + Math.random() * baseMs);
        }
      }
    }
    runningRef.current = false;
    return { ok: false, error: lastError, attempt };
  }

  return { run, pending: runningRef.current, attempt };
}
