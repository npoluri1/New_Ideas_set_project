"""Storage layer public API."""
# AUTO-DOCUMENTATION: logical comments: src/storage/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .db import (
    save_order, list_orders, get_order,
    upsert_position, list_positions,
    save_alert, list_alerts, delete_alert,
    save_checkpoint, latest_checkpoint, list_checkpoints,
    stats, backend_status, StorageUnavailable,
    SCHEMA, DB_PATH,
)
