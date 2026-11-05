"""
Deterministic integer hashing for the broker simulation.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/hashutil.py
# Purpose: Provide a stable, dependency-free hash so simulated quotes, option greeks and
# fundamentals are reproducible across restarts and tests.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

def hash32(text: str) -> int:
    """FNV-1a 32-bit hash consistent with src/tradeworld engine seeding."""
    h = 2166136261
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 16777619) & 0xFFFFFFFF
    return h