"""shared_link.py - Ensures shared/ is on sys.path.

Import at the top of any project script:
    import shared_link  # noqa: F401
"""
# AUTO-DOCUMENTATION: logical comments: shared_link.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import sys
from pathlib import Path


# Purpose: Define the function `_setup` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _setup():
    _this = Path(__file__).resolve()
    _project_dir = _this.parent
    _root_dir = _project_dir.parent
    _shared_dir = _root_dir / "shared"
    for p in [_root_dir, _shared_dir]:
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))


_setup()
