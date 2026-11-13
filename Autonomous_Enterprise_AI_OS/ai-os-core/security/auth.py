import hashlib
import hmac
import time
import uuid
from typing import Optional


class APIKeyManager:
    def __init__(self):
        self.keys: dict[str, dict] = {}

    def generate_key(self, tenant_id: str, role: str, expiry_days: int = 365) -> str:
        key_id = str(uuid.uuid4())
        secret = uuid.uuid4().hex
        api_key = f"mm_{key_id}_{secret}"
        self.keys[key_id] = {
            "tenant_id": tenant_id,
            "role": role,
            "secret": secret,
            "created_at": time.time(),
            "expires_at": time.time() + (expiry_days * 86400),
            "enabled": True,
        }
        return api_key

    def validate_key(self, api_key: str) -> Optional[dict]:
        parts = api_key.split("_")
        if len(parts) != 3 or parts[0] != "mm":
            return None
        key_id = parts[1]
        secret = parts[2]
        record = self.keys.get(key_id)
        if not record:
            return None
        if not record["enabled"]:
            return None
        if time.time() > record["expires_at"]:
            return None
        if record["secret"] != secret:
            return None
        return {"tenant_id": record["tenant_id"], "role": record["role"]}

    def revoke_key(self, key_id: str):
        if key_id in self.keys:
            self.keys[key_id]["enabled"] = False


class RBACManager:
    def __init__(self):
        self.roles: dict[str, list[str]] = {
            "admin": ["*"],
            "operator": ["read", "write", "execute"],
            "analyst": ["read"],
            "agent": ["read", "write", "execute"],
            "auditor": ["read", "audit"],
        }

    def check_permission(self, role: str, permission: str) -> bool:
        perms = self.roles.get(role, [])
        return "*" in perms or permission in perms
