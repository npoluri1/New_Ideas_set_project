"""shared_link.py - Ensures shared/ is on sys.path.

Import at the top of any project script:
    import shared_link  # noqa: F401
"""

import sys
from pathlib import Path


def _setup():
    _this = Path(__file__).resolve()
    _project_dir = _this.parent
    _root_dir = _project_dir.parent
    _shared_dir = _root_dir / "shared"
    for p in [_root_dir, _shared_dir]:
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))


_setup()
