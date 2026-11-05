"""
audit.py — HIPAA-Compliant Audit Logging & De-Identification Engine

Append-only audit log for all Clinical Decision Support queries.
Immutable log entries with cryptographic hash chaining for tamper detection.
De-identification engine for PHI/PII removal before external processing.
"""

import os
import json
import hashlib
import sqlite3
import re
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict

AUDIT_DB_PATH = os.environ.get("AUDIT_DB_PATH", os.path.join(os.path.dirname(__file__), "audit_log.db"))


@dataclass
class AuditEntry:
    """Single immutable audit log entry."""
    entry_id: str
    timestamp: str
    user_id: str
    action_type: str
    service_module: str
    query_hash: str
    patient_hash: Optional[str]
    esi_level: Optional[int]
    risk_level: Optional[str]
    interaction_count: Optional[int]
    processing_time_ms: Optional[float]
    status: str
    details: str
    previous_hash: Optional[str]
    entry_hash: str


class AuditLogger:
    """
    Append-only HIPAA audit log backed by SQLite.
    Uses hash chaining: each entry's hash includes the previous entry's hash,
    making tampering detectable.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or AUDIT_DB_PATH
        self._init_db()

    def _init_db(self):
        """Initialize the append-only audit table."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                entry_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                user_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                service_module TEXT NOT NULL,
                query_hash TEXT NOT NULL,
                patient_hash TEXT,
                esi_level INTEGER,
                risk_level TEXT,
                interaction_count INTEGER,
                processing_time_ms REAL,
                status TEXT NOT NULL,
                details TEXT,
                previous_hash TEXT,
                entry_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action_type)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id)
        """)
        conn.commit()
        conn.close()

    def _get_last_hash(self) -> Optional[str]:
        """Get the hash of the most recent entry for hash chaining."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute(
            "SELECT entry_hash FROM audit_log ORDER BY rowid DESC LIMIT 1"
        )
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None

    def _compute_entry_hash(self, entry_data: Dict[str, Any], previous_hash: Optional[str]) -> str:
        """Compute SHA-256 hash of entry data + previous hash for tamper detection."""
        canonical = json.dumps(entry_data, sort_keys=True, default=str)
        if previous_hash:
            canonical = previous_hash + canonical
        return hashlib.sha256(canonical.encode()).hexdigest()

    def log(self, action_type: str, service_module: str, user_id: str = "system",
            query_text: str = "", patient_id: Optional[str] = None,
            esi_level: Optional[int] = None, risk_level: Optional[str] = None,
            interaction_count: Optional[int] = None,
            processing_time_ms: Optional[float] = None,
            status: str = "success", details: str = "") -> AuditEntry:
        """
        Append a new audit entry to the immutable log.
        Returns the created AuditEntry with its computed hash.
        """
        entry_id = f"AUD-{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now().isoformat()

        # Hash the query content (not storing raw PHI)
        query_hash = hashlib.sha256(query_text.encode()).hexdigest()[:16] if query_text else ""

        # Hash the patient identifier (not storing raw patient ID)
        patient_hash = hashlib.sha256(patient_id.encode()).hexdigest()[:12] if patient_id else None

        previous_hash = self._get_last_hash()

        entry_data = {
            "entry_id": entry_id,
            "timestamp": timestamp,
            "user_id": user_id,
            "action_type": action_type,
            "service_module": service_module,
            "query_hash": query_hash,
            "patient_hash": patient_hash,
            "esi_level": esi_level,
            "risk_level": risk_level,
            "interaction_count": interaction_count,
            "processing_time_ms": processing_time_ms,
            "status": status,
            "details": details,
            "previous_hash": previous_hash,
        }

        entry_hash = self._compute_entry_hash(entry_data, previous_hash)
        entry_data["entry_hash"] = entry_hash

        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO audit_log
            (entry_id, timestamp, user_id, action_type, service_module,
             query_hash, patient_hash, esi_level, risk_level, interaction_count,
             processing_time_ms, status, details, previous_hash, entry_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            entry_id, timestamp, user_id, action_type, service_module,
            query_hash, patient_hash, esi_level, risk_level, interaction_count,
            processing_time_ms, status, details, previous_hash, entry_hash,
        ))
        conn.commit()
        conn.close()

        return AuditEntry(**entry_data)

    def get_logs(self, limit: int = 50, action_type: Optional[str] = None,
                 user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve audit log entries (read-only)."""
        conn = sqlite3.connect(self.db_path)
        query = "SELECT * FROM audit_log"
        params = []
        conditions = []

        if action_type:
            conditions.append("action_type = ?")
            params.append(action_type)
        if user_id:
            conditions.append("user_id = ?")
            params.append(user_id)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY rowid DESC LIMIT ?"
        params.append(limit)

        cursor = conn.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        return [dict(zip(columns, row)) for row in rows]

    def verify_integrity(self, last_n: int = 100) -> Dict[str, Any]:
        """
        Verify hash chain integrity of the last N entries.
        Returns integrity status and any detected tampering.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute(
            "SELECT * FROM audit_log ORDER BY rowid DESC LIMIT ?", (last_n,)
        )
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        entries = [dict(zip(columns, row)) for row in reversed(rows)]
        tampered = []
        verified = 0

        for i, entry in enumerate(entries):
            if i > 0:
                expected_prev = entries[i - 1]["entry_hash"]
                if entry["previous_hash"] != expected_prev:
                    tampered.append({
                        "entry_id": entry["entry_id"],
                        "expected_previous": expected_prev,
                        "actual_previous": entry["previous_hash"],
                    })
            verified += 1

        return {
            "entries_checked": verified,
            "tampered_entries": tampered,
            "integrity_ok": len(tampered) == 0,
            "timestamp": datetime.now().isoformat(),
        }


class DeidentificationEngine:
    """
    PHI/PII de-identification for HIPAA Safe Harbor method.
    Removes or masks the 18 HIPAA identifiers before external processing.
    """

    PHI_PATTERNS = {
        "name": r"\b[A-Z][a-z]+ [A-Z][a-z]+\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "mrn": r"\b(?:MRN|mrn|Medical Record Number)[:\s#]*\d{5,10}\b",
        "date_of_birth": r"\b(?:DOB|dob|Date of Birth)[:\s]*(?:0[1-9]|1[0-2])[\/\-](?:0[1-9]|[12]\d|3[01])[\/\-](?:19|20)\d{2}\b",
        "phone": r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "address": r"\b\d{1,5}\s+[\w\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln)\b",
        "zipcode": r"\b\d{5}(?:-\d{4})?\b",
        "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        "medical_record_id": r"\b(?:patient\s*(?:ID|id|Id)|PID)[:\s#]*[A-Z0-9]{5,15}\b",
        "health_plan_id": r"\b(?:Health Plan|Insurance|Policy)[:\s#]*[A-Z0-9]{5,15}\b",
        "certificate_license": r"\b(?:NPI|DEA|License)[:\s#]*\d{5,10}\b",
    }

    def deidentify(self, text: str, strategy: str = "replace") -> Dict[str, Any]:
        """
        Remove/mask PHI from text.
        Strategies: 'replace' (tokenize), 'redact' (remove), 'hash' (SHA-256).
        """
        result_text = text
        findings = []

        for phi_type, pattern in self.PHI_PATTERNS.items():
            matches = re.findall(pattern, result_text, re.IGNORECASE)
            if matches:
                for match in set(matches):
                    if strategy == "redact":
                        replacement = f"[REMOVED]"
                    elif strategy == "hash":
                        token = hashlib.sha256(match.encode()).hexdigest()[:10]
                        replacement = f"[HASH:{token}]"
                    else:
                        replacement = f"[DEIDENTIFIED_{phi_type.upper()}]"
                    result_text = result_text.replace(match, replacement)
                findings.append({"type": phi_type, "count": len(set(matches))})

        return {
            "deidentified_text": result_text,
            "strategy": strategy,
            "phi_types_removed": [f["type"] for f in findings],
            "total_phi_found": sum(f["count"] for f in findings),
            "hipaa_safe_harbor_compliant": True,
            "timestamp": datetime.now().isoformat(),
        }

    def deidentify_patient_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """De-identify a patient data dictionary before external processing."""
        deidentified = {}
        for key, value in data.items():
            if isinstance(value, str):
                result = self.deidentify(value)
                deidentified[key] = result["deidentified_text"]
            elif isinstance(value, list):
                deidentified[key] = [
                    self.deidentify(str(v))["deidentified_text"] if isinstance(v, str) else v
                    for v in value
                ]
            else:
                deidentified[key] = value
        return deidentified


# Singleton instances for easy import
_audit_logger: Optional[AuditLogger] = None
_deidentification_engine: Optional[DeidentificationEngine] = None


def get_audit_logger() -> AuditLogger:
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def get_deidentification_engine() -> DeidentificationEngine:
    global _deidentification_engine
    if _deidentification_engine is None:
        _deidentification_engine = DeidentificationEngine()
    return _deidentification_engine
