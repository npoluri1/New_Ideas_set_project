from __future__ import annotations

import logging
import os

import uvicorn

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    reload_enabled = os.getenv("API_RELOAD", "false").lower() == "true"

    logger.info("Starting AI Stack Core API on %s:%s", host, port)
    uvicorn.run(
        "ai_stack_core.api.main_router:create_app",
        host=host,
        port=port,
        reload=reload_enabled,
        factory=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
