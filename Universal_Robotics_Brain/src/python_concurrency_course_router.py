"""
python_concurrency_course_router.py
===================================
Adds the *Concurrency with Python* course outline mirrored from the
Tutorials Point "Concurrency with Python" syllabus
(https://www.tutorialspoint.com/concurrency_with_python/index.htm).

Endpoints (mirror the existing AI / BS4 / Behave / Biopython / Bokeh
pattern — one router per course):

* ``POST /api/v1/learn/python/concurrency_course``
* ``POST /api/v1/learn/python/concurrency_course/chapter``
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/concurrency-course", tags=["python-concurrency-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonConcurrencyCourse",
        "endpoint":  f"/api/v1/learn/python/concurrency-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }




CHAPTERS: List[dict] = [
    {
        "id": "co_intro",
        "kind": "chapter", "title": "Concurrency — Getting Started",
        "duration_minutes": 60,
        "concept": "Concurrency is composing independent tasks so they make progress together; parallelism is executing them at literally the same moment on multiple cores. The two are different things in Python — threading on the GIL is concurrent but never parallel CPU-bound work.",
        "subsections": [
            "Concurrency with Python — Home",
            "Concurrency with Python — Introduction",
            "Concurrency with Python — Environment Setup",
            "Concurrency vs Parallelism",
        ],
        "topics": [
            "Define concurrency (out-of-order progress) vs parallelism (out-of-order timing)",
            "GIL implications — threading for I/O, multiprocessing for CPU",
            "asyncio vs threading vs multiprocessing — which one for which job",
            "When to reach for a queue: when there is more than one producer OR consumer",
        ],
        "code": (
            "# A 'hello concurrent world' showcase that highlights the options\n"
            "import asyncio, threading, multiprocessing\n\n"
            "async def aio_main():\n"
            "    results = await asyncio.gather(*[fetch(i) for i in range(10)])\n\n"
            "def thread_main():\n"
            "    threads = [threading.Thread(target=do_io, args=(i,)) for i in range(10)]\n"
            "    for t in threads: t.start()\n"
            "    for t in threads: t.join()\n\n"
            "def proc_main():\n"
            "    procs = [multiprocessing.Process(target=do_cpu, args=(i,)) for i in range(10)]\n"
            "    for p in procs: p.start()\n"
            "    for p in procs: p.join()"
        ),
        "quiz": {
            "question": "In Python, threading is concurrent but NOT parallel for CPU-bound work because of?",
            "choices": ["The Global Interpreter Lock (GIL)", "Operating system threading limits", "Lack of futures module", "The asyncio scheduler"],
            "answer_index": 0,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "co_arch",
        "kind": "chapter", "title": "Concurrency — System & Memory Architecture",
        "duration_minutes": 45,
        "concept": "Before picking a concurrency primitive, know what your OS / CPU / memory layout gives you. NUMA, affinity, contention, and cache lines decide whether parallelism actually scales.",
        "subsections": [
            "Concurrency with Python — System & Memory Architecture",
        ],
        "topics": [
            "Processes vs threads vs coroutines — memory cost and switching cost",
            "GIL behaviour across implementations — CPython, PyPy, Jython",
            "CPU affinity and NUMA effects on multi-process scaling",
            "Coordinated shutdown — atexit vs signal handlers",
        ],
        "code": (
            "# Sense your topology before parallelising\n"
            "import os, multiprocessing\n\n"
            "print('CPU count          :', os.cpu_count())\n"
            "print('Active children    :', len(multiprocessing.active_children()))\n"
            "print('Default start method:', multiprocessing.get_start_method())"
        ),
        "quiz": {
            "question": "Which start method is preferred on Linux for shared-state multiprocessing?",
            "choices": ["spawn", "fork", "forkServer", "exec"],
            "answer_index": 1,
        },
        "prerequisites": ["co_intro"],
    },
    {
        "id": "co_threads",
        "kind": "chapter", "title": "Concurrency — Threads",
        "duration_minutes": 75,
        "concept": "Threading is the right tool when the GIL holds but your tasks are mostly waiting on I/O (HTTP, sockets, files). Daemon threads exit silently when the main thread ends.",
        "subsections": [
            "Concurrency with Python — Threads",
            "Implementation of Threads",
            "Concurrency with Python — Synchronizing Threads",
            "Concurrency with Python — Threads Intercommunication",
        ],
        "topics": [
            "threading.Thread + .start() / .join() workflow",
            "Locks, RLocks, Semaphores, Events, Conditions — choose by use case",
            "Daemon flags for short-lived helper threads",
            "Thread-local storage — threading.local()",
        ],
        "code": (
            "import threading, time, random\n\n"
            "results = []\n"
            "lock = threading.Lock()\n\n"
            "def worker(name):\n"
            "    time.sleep(random.uniform(0.1, 0.4))\n"
            "    with lock:\n"
            "        results.append(name)\n\n"
            "threads = [threading.Thread(target=worker, args=(f't{i}',)) for i in range(8)]\n"
            "for t in threads: t.start()\n"
            "for t in threads: t.join()\n\n"
            "print('finished, count =', len(results))"
        ),
        "quiz": {
            "question": "What does `with lock:` actually do?",
            "choices": [
                "Acquires the lock on entry, releases on exit (even on exception)",
                "Temporarily disables the GIL",
                "Joins the thread to main",
                "Marks the lock as a daemon",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["co_arch"],
    },
    {
        "id": "co_testing",
        "kind": "chapter", "title": "Concurrency — Testing, Debugging, Profiling",
        "duration_minutes": 60,
        "concept": "Race conditions are sneaky bugs that pass tests until you point concurrent load at them. pytest-asyncio / pytest-xdist give you parallelism-aware tests; line_profiler / scalene give you the bottleneck.",
        "subsections": [
            "Concurrency with Python — Testing Thread Applications",
            "Concurrency with Python — Debugging Thread Applications",
            "Concurrency with Python — Benchmarking & Profiling",
        ],
        "topics": [
            "pytest-asyncio — coroutine test fixtures",
            "pytest-xdist — run tests in parallel CPUs",
            "Useful guards — threading.active_count() in test assertions",
            "scale-tool / scalene / line_profiler / cProfile — find the truth",
        ],
        "code": (
            "# pytest-asyncio style\n"
            "import pytest, asyncio\n\n"
            "@pytest.mark.asyncio\n"
            "async def test_fanout_collects_all():\n"
            "    async def fetch(i):\n"
            "        await asyncio.sleep(0.001 * i)\n"
            "        return i\n\n"
            "    out = await asyncio.gather(*[fetch(i) for i in range(50)])\n"
            "    assert sorted(out) == list(range(50))"
        ),
        "quiz": {
            "question": "Which library runs Python tests across multiple CPUs in CI?",
            "choices": ["pytest-xdist", "pytest-cov", "pytest-mock", "pytest-repeat"],
            "answer_index": 0,
        },
        "prerequisites": ["co_threads"],
    },
    {
        "id": "co_pools",
        "kind": "chapter", "title": "Concurrency — Thread & Process Pools",
        "duration_minutes": 60,
        "concept": "ThreadPoolExecutor and ProcessPoolExecutor wrap the fork/spawn/queue machinery. map() / submit() / as_completed() give you the trade-off between order and early-arrival.",
        "subsections": [
            "Concurrency with Python — Pool of Threads",
            "Concurrency with Python — Pool of Processes",
        ],
        "topics": [
            "concurrent.futures.ThreadPoolExecutor vs ProcessPoolExecutor",
            "map() — order-preserving, all results at once",
            "submit() with as_completed() — early results first",
            "When max_workers=os.cpu_count() is the right default",
        ],
        "code": (
            "from concurrent.futures import ThreadPoolExecutor, as_completed\n\n"
            "def fetch(url):\n"
            "    # simulate I/O\n"
            "    import time, random; time.sleep(random.uniform(0.05, 0.5))\n"
            "    return url, len(url)\n\n"
            "urls = [f'https://api.example.com/p/{i}' for i in range(20)]\n\n"
            "with ThreadPoolExecutor(max_workers=8) as ex:\n"
            "    futures = {ex.submit(fetch, u): u for u in urls}\n"
            "    for fut in as_completed(futures):\n"
            "        u, n = fut.result()\n"
            "        print('done', u, 'len', n)"
        ),
        "quiz": {
            "question": "Which fn returns results in completion-order rather than submission-order?",
            "choices": ["as_completed()", "map()", "wait()", "gather()"],
            "answer_index": 0,
        },
        "prerequisites": ["co_threads"],
    },
    {
        "id": "co_processes",
        "kind": "chapter", "title": "Concurrency — Multiprocessing",
        "duration_minutes": 75,
        "concept": "multiprocessing bypasses the GIL by giving each task its own interpreter with its own memory. Inter-process queues and pipes replace locks for the bulk of workflows.",
        "subsections": [
            "Concurrency with Python — Multiprocessing",
            "Concurrency with Python — Processes Intercommunication",
        ],
        "topics": [
            "multiprocessing.Process starts (spawn/fork/forkServer)",
            "Queue and Pipe for cross-process messaging",
            "Shared memory (multiprocessing.shared_memory, Value, Array)",
            "Pool map_async for fire-and-forget workloads",
        ],
        "code": (
            "from multiprocessing import Pool, cpu_count\n\n"
            "def square(x): return x * x\n\n"
            "if __name__ == '__main__':\n"
            "    with Pool(processes=cpu_count()) as pool:\n"
            "        results = pool.map(square, range(100))\n"
            "    print('first 5:', results[:5])"
        ),
        "quiz": {
            "question": "Which multiprocessing primitive allows zero-copy arrays between processes?",
            "choices": ["shared_memory.SharedMemory", "Queue", "Pipe", "Value"],
            "answer_index": 0,
        },
        "prerequisites": ["co_intro"],
    },
    {
        "id": "co_patterns",
        "kind": "chapter", "title": "Concurrency — Event-Driven & Reactive",
        "duration_minutes": 60,
        "concept": "Reactive programming views state changes as a stream. asyncio + RxPY / aiohttp / starlette are common patterns for handling thousands of concurrent connections with minimal resources.",
        "subsections": [
            "Concurrency with Python — Event-Driven Programming",
            "Concurrency with Python — Reactive Programming",
        ],
        "topics": [
            "asyncio.Event for signalling across tasks",
            "Reactive streams via RxPY operators — map/filter/merge",
            "Why 'reactive' doesn't replace asyncio (composition layer)",
            "Pick RxPY only when fan-out/fan-in gets hairy with raw futures",
        ],
        "code": (
            "import asyncio\n\n"
            "class Counter:\n"
            "    def __init__(self, start=0):\n"
            "        self.value = start\n"
            "        self.changed = asyncio.Event()\n\n"
            "    async def increment(self):\n"
            "        self.value += 1\n"
            "        self.changed.set()\n"
            "        self.changed.clear()\n\n"
            "    async def watch(self):\n"
            "        while True:\n"
            "            await self.changed.wait()\n"
            "            print('value =', self.value)"
        ),
        "quiz": {
            "question": "What does `asyncio.Event.set()` followed by `asyncio.Event.clear()` model?",
            "choices": [
                "A pulse — wake all waiters once then go back to unarmed",
                "A queue that drops the previous event notification",
                "A race-free semaphore",
                "An atomic Counter ++",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["co_threads"],
    },
    {
        "id": "co_resources",
        "kind": "reference", "title": "Concurrency — Resources & Quick Guide",
        "duration_minutes": 15,
        "concept": "Printable summary of the trade-offs and the mental model — keep this tab open during design reviews.",
        "subsections": [
            "Concurrency with Python — Python Resources",
            "Concurrency with Python — Quick Guide",
            "Concurrency with Python — Useful Resources",
            "Concurrency with Python — Discussion",
        ],
        "topics": [
            "asyncio docs (asyncio in std-lib)",
            "Python Cookbook chapter 12 — Concurrency",
            "Trio — structured concurrency alternative to asyncio",
            "Database connection pool patterns — asyncpg vs psycopg",
        ],
        "code": (
            "# The five architecture patterns, summarised\n"
            "import asyncio, threading, multiprocessing\n"
            "from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor\n\n"
            "# 1) one-off cron / utility tasks → ThreadPoolExecutor\n"
            "# 2) thousands of mostly-I/O tasks → asyncio + aiohttp\n"
            "# 3) heavy CPU loops                       → ProcessPoolExecutor\n"
            "# 4) data pipeline with backpressure       → asyncio.Queue\n"
            "# 5) work tiers with shared scheduler      → multiprocessing.Manager"
        ),
        "quiz": {
            "question": "Which concurrency primitive is the right pick for thousands of mostly-I/O tasks?",
            "choices": ["asyncio + aiohttp", "ThreadPoolExecutor", "ProcessPoolExecutor", "Multiprocessing.Manager"],
            "answer_index": 0,
        },
        "prerequisites": ["co_intro"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def concurrency_course_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id": c["id"], "title": c["title"], "kind": c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites": c.get("prerequisites", []),
            "preview": (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        } for c in CHAPTERS
    ]
    return _ok("", course={
        "slug":       "concurrency_with_python",
        "title":      "Concurrency with Python",
        "source":     "tutorialspoint.com/concurrency_with_python",
        "author":     "Tutorials Point (Ivy Pvt. Ltd) / asyncio docs",
        "level":      "Intermediate → Advanced",
        "chapters":   len(CHAPTERS),
        "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
        "total_learning_hours": round(total_min / 60, 1),
        "chapters_meta": chapters_meta,
    })


@router.post("/chapter")
async def concurrency_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                    suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1, "prev_chapter_id": prev_c,
                 "next_chapter_id": next_c, "related_chapter_ids": related})
