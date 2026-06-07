"""Autonomous_Production_Support_Platform - FastAPI application powered by AI Stack Core."""

import sys
from pathlib import Path

_shared_dir = Path(__file__).resolve().parent.parent / "shared"
if str(_shared_dir) not in sys.path:
    sys.path.insert(0, str(_shared_dir.parent))

from shared.ai_stack_core.api.main_router import create_base_app, register_common_health, run_app
from domain_routes import router as domain_router

project_name = "Autonomous_Production_Support_Platform"
api_prefix = "/api/v1/autonomous-production-support-platform"

app = create_base_app(project_name, version="1.0.0")
register_common_health(app, project_name)
app.include_router(domain_router, prefix=api_prefix, tags=["domain"])


if __name__ == "__main__":
    run_app(app, host="0.0.0.0", port=8218)