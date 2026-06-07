#!/usr/bin/env python3
"""
run_all_projects.py - Launch multiple AI Stack Core projects simultaneously.

Each project runs on its own unique port (8000 + index), with logging to
separate files under shared/logs/. Supports concurrency limits so you can
run N projects at a time to avoid overwhelming your system.

Usage:
    python shared/run_all_projects.py                          # run all projects
    python shared/run_all_projects.py --max 10                 # run 10 at a time
    python shared/run_all_projects.py --max 5 --port-start 9000
    python shared/run_all_projects.py --filter "Medical"       # only matching projects
    python shared/run_all_projects.py --filter "AI_Medical" --reload
    python shared/run_all_projects.py --list                   # just list projects
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
SHARED_DIR = Path(__file__).resolve().parent
LOGS_DIR = SHARED_DIR / "logs"
EXCLUDE_DIRS = {"shared", "tests", ".git", "__pycache__", ".venv", "venv", "node_modules"}


def get_all_projects() -> List[str]:
    return sorted(
        d.name for d in ROOT_DIR.iterdir()
        if d.is_dir() and d.name not in EXCLUDE_DIRS
    )


def filter_projects(projects: List[str], filter_text: Optional[str]) -> List[str]:
    if not filter_text:
        return projects
    filter_lower = filter_text.lower()
    matched = [p for p in projects if filter_lower in p.lower()]
    if not matched:
        logger.warning(f"No projects match filter '{filter_text}'")
        sys.exit(1)
    return matched


def run_single_project(project_name: str, host: str, port: int, reload: bool, log_dir: Path) -> subprocess.Popen:
    """Launch a single project as a subprocess. Returns Popen handle."""
    project_dir = ROOT_DIR / project_name
    main_py = project_dir / "main.py"
    if not main_py.exists():
        main_py = project_dir / "src" / "main.py"
    if not main_py.exists():
        logger.warning(f"Skipping {project_name}: no main.py found")
        return None

    env = os.environ.copy()
    pythonpath = env.get("PYTHONPATH", "")
    paths = [str(ROOT_DIR), str(SHARED_DIR)]
    if pythonpath:
        paths.append(pythonpath)
    env["PYTHONPATH"] = os.pathsep.join(paths)

    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{project_name}.log"
    err_file = log_dir / f"{project_name}.err.log"

    cmd = [
        sys.executable, "-m", "uvicorn",
        "main:app",
        "--host", host,
        "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")

    try:
        log_fh = open(log_file, "a")
        err_fh = open(err_file, "a")
        log_fh.write(f"\n{'='*60}\nStarted at {datetime.now().isoformat()}\n{'='*60}\n")
        log_fh.flush()

        process = subprocess.Popen(
            cmd,
            cwd=str(project_dir),
            env=env,
            stdout=log_fh,
            stderr=err_fh,
            text=True,
        )
        return process
    except Exception as e:
        logger.error(f"Failed to launch {project_name}: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Launch multiple AI Stack Core projects simultaneously.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--max", "-m", type=int, default=0,
                        help="Maximum number of projects to run concurrently (0 = all)")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind all projects to")
    parser.add_argument("--port-start", type=int, default=8000,
                        help="Starting port number (default: 8000)")
    parser.add_argument("--reload", "-r", action="store_true",
                        help="Enable auto-reload for all projects")
    parser.add_argument("--filter", "-f", type=str, default=None,
                        help="Only run projects whose name contains this text")
    parser.add_argument("--list", "-l", action="store_true",
                        help="List projects and exit")
    parser.add_argument("--timeout", type=int, default=None,
                        help="Stop all projects after N seconds")

    args = parser.parse_args()

    projects = get_all_projects()
    projects = filter_projects(projects, args.filter)

    if args.list:
        print(f"Found {len(projects)} projects:\n")
        for i, p in enumerate(projects):
            port = args.port_start + projects.index(p)
            has_main = " [main.py]" if (ROOT_DIR / p / "main.py").exists() or (ROOT_DIR / p / "src" / "main.py").exists() else ""
            print(f"  [{i:3d}] port {port:5d}  {p}{has_main}")
        return

    if not projects:
        logger.error("No projects to run")
        sys.exit(1)

    max_concurrent = args.max if args.max > 0 else len(projects)
    log_dir = LOGS_DIR

    logger.info(f"Launching up to {max_concurrent} projects at a time")
    logger.info(f"Total projects: {len(projects)}")
    logger.info(f"Host: {args.host}, Start port: {args.port_start}")
    logger.info(f"Logs: {log_dir}")
    logger.info("=" * 60)

    summary_path = log_dir / "run_all_projects_summary.json"
    summary = {
        "started_at": datetime.now().isoformat(),
        "host": args.host,
        "port_start": args.port_start,
        "max_concurrent": max_concurrent,
        "projects": [],
    }

    active_processes = {}
    start_time = time.time()

    try:
        batch_size = max_concurrent
        for batch_start in range(0, len(projects), batch_size):
            batch = projects[batch_start:batch_start + batch_size]
            batch_num = batch_start // batch_size + 1
            total_batches = (len(projects) + batch_size - 1) // batch_size

            logger.info(f"\n--- Batch {batch_num}/{total_batches} ({len(batch)} projects) ---")

            for project_name in batch:
                index = projects.index(project_name)
                port = args.port_start + index
                proc = run_single_project(project_name, args.host, port, args.reload, log_dir)
                if proc:
                    active_processes[project_name] = {
                        "process": proc,
                        "port": port,
                        "index": index,
                    }
                    logger.info(f"  Started {project_name} on port {port} (PID {proc.pid})")
                    summary["projects"].append({
                        "name": project_name,
                        "port": port,
                        "pid": proc.pid,
                        "status": "started",
                    })

            if batch_start + batch_size < len(projects):
                logger.info(f"\nBatch {batch_num} complete. Waiting for processes to finish before next batch...")
                for pname, pinfo in list(active_processes.items()):
                    if pinfo["process"].poll() is None:
                        logger.info(f"  {pname} (PID {pinfo['process'].pid}) still running, waiting...")

                # Wait for the batch processes
                for pname, pinfo in list(active_processes.items()):
                    pinfo["process"].wait()
                    logger.info(f"  {pname} stopped (exit code: {pinfo['process'].returncode})")

                active_processes.clear()

        # If max_concurrent >= len(projects), they all keep running
        if active_processes:
            logger.info(f"\nAll {len(active_processes)} projects launched and running.")
            logger.info(f"Port range: {args.port_start} - {args.port_start + len(projects) - 1}")
            logger.info("Processes running:")
            for pname, pinfo in sorted(active_processes.items(), key=lambda x: x[1]["port"]):
                logger.info(f"  http://{args.host}:{pinfo['port']:5d}  {pname}")

            elapsed = time.time() - start_time
            summary["status"] = "running"
            summary["running_count"] = len(active_processes)
            summary["elapsed_seconds"] = round(elapsed, 1)

            with open(summary_path, "w") as f:
                json.dump(summary, f, indent=2, default=str)
            logger.info(f"\nSummary saved to {summary_path}")

            if args.timeout:
                logger.info(f"Will stop all projects in {args.timeout} seconds...")
                try:
                    for remaining in range(args.timeout, 0, -1):
                        print(f"\r  Stopping in {remaining}s... Ctrl+C to stop now", end="")
                        time.sleep(1)
                    print()
                except KeyboardInterrupt:
                    logger.info("Interrupted by user")
                finally:
                    for pname, pinfo in list(active_processes.items()):
                        pinfo["process"].terminate()
                        logger.info(f"  Terminated {pname}")
            else:
                logger.info("\nPress Ctrl+C to stop all projects")
                try:
                    while True:
                        time.sleep(1)
                        # Check for dead processes
                        for pname, pinfo in list(active_processes.items()):
                            if pinfo["process"].poll() is not None:
                                logger.warning(f"  {pname} stopped unexpectedly (exit code: {pinfo['process'].returncode})")
                                pinfo["process"].terminate()
                                pinfo["process"].wait()
                                del active_processes[pname]
                        if not active_processes:
                            logger.info("All processes have stopped.")
                            break
                except KeyboardInterrupt:
                    logger.info("\nShutting down all projects...")
                finally:
                    for pname, pinfo in list(active_processes.items()):
                        pinfo["process"].terminate()
                        try:
                            pinfo["process"].wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            pinfo["process"].kill()
                        logger.info(f"  Stopped {pname} (port {pinfo['port']})")
                    logger.info("All projects stopped.")

        summary["status"] = "completed"
        summary["completed_at"] = datetime.now().isoformat()
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2, default=str)

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user. Cleaning up...")
        for pname, pinfo in list(active_processes.items()):
            pinfo["process"].terminate()
            try:
                pinfo["process"].wait(timeout=5)
            except subprocess.TimeoutExpired:
                pinfo["process"].kill()
            logger.info(f"  Stopped {pname}")
        summary["status"] = "interrupted"
        summary["completed_at"] = datetime.now().isoformat()
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2, default=str)
        logger.info("Cleanup complete.")


if __name__ == "__main__":
    main()
