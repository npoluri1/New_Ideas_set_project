#!/usr/bin/env python3
"""
run_project.py - Run a single project from the AI Stack Core workspace.

Sets up PYTHONPATH to include shared/ and the root directory, then launches
the project's main.py with uvicorn.

Usage:
    python shared/run_project.py AI_Medical_Diagnosis_Engine
    python shared/run_project.py AI_Medical_Diagnosis_Engine --port 9000
    python shared/run_project.py AI_Medical_Diagnosis_Engine --host 127.0.0.1 --reload
    python shared/run_project.py AI_Medical_Diagnosis_Engine --help
    python shared/run_project.py --list
"""

import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
SHARED_DIR = Path(__file__).resolve().parent
EXCLUDE_DIRS = {"shared", "tests", ".git", "__pycache__", ".venv", "venv", "node_modules"}


def find_project(name: str) -> Path:
    """Find a project directory by name (exact or partial match)."""
    name_clean = name.strip().replace(" ", "_")
    exact = ROOT_DIR / name_clean
    if exact.is_dir():
        return exact

    matches = []
    for d in ROOT_DIR.iterdir():
        if d.is_dir() and d.name not in EXCLUDE_DIRS:
            if name_clean.lower() in d.name.lower():
                matches.append(d)
    if len(matches) == 1:
        return matches[0]
    elif len(matches) > 1:
        print("Multiple matches found:")
        for m in matches:
            print(f"  {m.name}")
        sys.exit(1)

    print(f"Project '{name}' not found in {ROOT_DIR}")
    sys.exit(1)


def list_projects():
    """List all available projects."""
    projects = sorted(
        d.name for d in ROOT_DIR.iterdir()
        if d.is_dir() and d.name not in EXCLUDE_DIRS
    )
    print(f"Found {len(projects)} projects in {ROOT_DIR}:\n")
    for p in projects:
        main_py = ROOT_DIR / p / "main.py"
        port_file = ROOT_DIR / p / ".port"
        port = port_file.read_text().strip() if port_file.exists() else "?"
        has_entry = " [main.py]" if main_py.exists() else ""
        project_dir = ROOT_DIR / p
        readme = project_dir / "README.md"
        desc = ""
        if readme.exists():
            for line in readme.read_text().split("\n"):
                s = line.strip()
                if s and not s.startswith("#"):
                    desc = s[:80]
                    break
        print(f"  {p:<55} port={port:<5}{has_entry}  {desc}")
    return 0


def run_project(project_dir: Path, host: str, port: int, reload: bool):
    """Run the project's main.py with uvicorn."""
    main_py = project_dir / "main.py"
    if not main_py.exists():
        # Try src/main.py fallback
        main_py = project_dir / "src" / "main.py"
    if not main_py.exists():
        print(f"Error: No main.py found in {project_dir.name}")
        print(f"  Expected at: {project_dir / 'main.py'}")
        print(f"  Or:          {project_dir / 'src' / 'main.py'}")
        sys.exit(1)

    project_name = project_dir.name

    env = os.environ.copy()
    pythonpath = env.get("PYTHONPATH", "")
    paths = [str(ROOT_DIR), str(SHARED_DIR)]
    if pythonpath:
        paths.append(pythonpath)
    env["PYTHONPATH"] = os.pathsep.join(paths)

    cmd = [
        sys.executable, "-m", "uvicorn",
        "main:app",
        "--host", host,
        "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")

    logger.info(f"Starting {project_name} on {host}:{port}")
    logger.info(f"  Script:   {main_py}")
    logger.info(f"  PYTHONPATH: {env['PYTHONPATH']}")
    logger.info(f"  Command:  {' '.join(cmd)}")
    print(f"\n  {project_name} running at http://{host}:{port}")
    print(f"  Health:   http://{host}:{port}/health")
    print(f"  Docs:     http://{host}:{port}/docs")
    print(f"  Press Ctrl+C to stop\n")

    subprocess.run(cmd, cwd=str(project_dir), env=env)


def main():
    parser = argparse.ArgumentParser(
        description="Run an AI Stack Core project.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("project", nargs="?", help="Project name (exact or partial match)")
    parser.add_argument("--port", type=int, default=None, help="Port to run on (default: auto-detect or 8000)")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload on code changes")
    parser.add_argument("--list", "-l", action="store_true", help="List all available projects")

    args = parser.parse_args()

    if args.list or not args.project:
        return list_projects()

    project_dir = find_project(args.project)
    project_name = project_dir.name

    if args.port is None:
        all_projects = sorted(
            d.name for d in ROOT_DIR.iterdir()
            if d.is_dir() and d.name not in EXCLUDE_DIRS
        )
        index = all_projects.index(project_name) if project_name in all_projects else 0
        port = 8000 + index
    else:
        port = args.port

    run_project(project_dir, args.host, port, args.reload)


if __name__ == "__main__":
    main()
