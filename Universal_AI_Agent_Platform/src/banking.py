"""
banking.py — Real Banking AI Features Module
Implements actual financial logic: fraud detection, KYC/AML screening,
credit scoring, transaction monitoring, regulatory compliance, SAR generation.
"""

import re
import uuid
import time
import math
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from collections import Counter
from statistics import mean, stdev

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from banking_data import (
    FRAUD_RULES, AML_SUSPICIOUS_PATTERNS, SANCTIONS_LIST, PEP_LIST,
    CREDIT_SCORE_FACTORS, CREDIT_SCORE_RANGES, DTI_THRESHOLDS,
    HIGH_RISK_COUNTRIES, REGULATORY_THRESHOLDS, KYC_DOCUMENT_TYPES,
    TRANSACTION_CATEGORIES,
)

log = logging.getLogger("banking")

router = APIRouter()

# ═══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class Transaction(BaseModel):
    transaction_id: Optional[str] = None
    account_id: str
    amount: float = Field(..., gt=0)
    currency: str = Field(default="USD")
    type: str = Field(..., description="debit|credit|transfer|wire|ach")
    counterparty: Optional[str] = None
    counterparty_country: Optional[str] = None
    merchant_name: Optional[str] = None
    merchant_category: Optional[str] = None
    timestamp: Optional[str] = None
    device_id: Optional[str] = None
    ip_address: Optional[str] = None
    channel: Optional[str] = Field(None, description="online|mobile|atm|branch|pos")
    is_international: bool = False
    description: Optional[str] = None

class FraudCheckRequest(BaseModel):
    transaction: Transaction
    account_age_days: Optional[int] = Field(None, ge=0)
    avg_monthly_transactions: Optional[int] = Field(None, ge=0)
    avg_transaction_amount: Optional[float] = Field(None, ge=0)
    recent_transactions: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    known_devices: Optional[List[str]] = Field(default_factory=list)
    known_countries: Optional[List[str]] = Field(default_factory=list)

class KYCRequest(BaseModel):
    customer_id: Optional[str] = None
    full_name: str
    date_of_birth: Optional[str] = None
    nationality: Optional[str] = None
    country_of_residence: Optional[str] = None
    document_type: Optional[str] = None
    document_number: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    employer: Optional[str] = None
    annual_income: Optional[float] = None
    source_of_funds: Optional[str] = None
    intended_use_of_account: Optional[str] = None
    pep_declared: bool = False
    sanctions_screen: bool = True

class AMLTransactionRequest(BaseModel):
    account_id: str
    transactions: List[Transaction]
    account_type: str = Field(default="individual", description="individual|business|corporate")
    account_open_date: Optional[str] = None
    customer_risk_rating: Optional[str] = Field(None, description="low|medium|high|critical")
    jurisdiction: Optional[str] = None
    business_type: Optional[str] = None

class CreditScoreRequest(BaseModel):
    customer_id: Optional[str] = None
    payment_history: str = Field(..., description="excellent|good|fair|poor|very_poor")
    num_late_payments_30: int = Field(default=0, ge=0)
    num_late_payments_60: int = Field(default=0, ge=0)
    num_late_payments_90: int = Field(default=0, ge=0)
    has_bankruptcy: bool = False
    has_foreclosure: bool = False
    total_credit_limit: float = Field(..., gt=0)
    total_credit_used: float = Field(..., ge=0)
    credit_history_years: float = Field(..., ge=0)
    num_active_accounts: int = Field(default=0, ge=0)
    account_types: List[str] = Field(default_factory=list, description="revolving|installment|mortgage|auto")
    num_hard_inquiries_12m: int = Field(default=0, ge=0)
    annual_income: Optional[float] = None
    monthly_debt_payments: Optional[float] = None
    employment_years: Optional[float] = None

class TransactionMonitoringRequest(BaseModel):
    account_id: str
    transactions: List[Transaction]
    account_type: str = "individual"
    account_open_date: Optional[str] = None
    monthly_avg_balance: Optional[float] = None
    business_type: Optional[str] = None
    jurisdiction: Optional[str] = None

class ComplianceCheckRequest(BaseModel):
    account_id: str
    transactions: Optional[List[Transaction]] = Field(default_factory=list)
    account_balance: Optional[float] = None
    jurisdiction: Optional[str] = None
    account_type: str = "individual"
    is_international: bool = False
    customer_risk_rating: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 1: FRAUD DETECTION
# ═══════════════════════════════════════════════════════════════════════════════

class FraudDetectionEngine:
    """Real-time transaction fraud scoring using rule-based + pattern analysis."""

    def score(self, req: FraudCheckRequest) -> Dict[str, Any]:
        tx = req.transaction
        triggered_rules = []
        total_risk = 0.0
        factors = []

        # Rule 1: High-value transaction
        if tx.amount > 10000:
            triggered_rules.append(self._trigger_rule("FR001", f"Transaction amount ${tx.amount:,.2f} exceeds $10,000 threshold"))
            total_risk += 25
            factors.append("high_value_transaction")

        # Rule 2: Rapid successive transactions
        if req.recent_transactions:
            recent_count = len(req.recent_transactions)
            if recent_count >= 5:
                triggered_rules.append(self._trigger_rule("FR002", f"{recent_count} transactions in recent window"))
                total_risk += 30
                factors.append("rapid_successive_transactions")

        # Rule 3: Geographic anomaly
        if req.known_countries and tx.counterparty_country:
            if tx.counterparty_country not in req.known_countries:
                triggered_rules.append(self._trigger_rule("FR003", f"Unusual country: {tx.counterparty_country} (known: {req.known_countries})"))
                total_risk += 35
                factors.append("geographic_anomaly")

        # Rule 4: Round amount pattern
        if req.recent_transactions:
            round_amounts = sum(1 for t in req.recent_transactions if t.get("amount", 0) > 0 and t["amount"] % 100 == 0)
            if round_amounts >= 3:
                triggered_rules.append(self._trigger_rule("FR004", f"{round_amounts} round-amount transactions detected"))
                total_risk += 20
                factors.append("round_amount_pattern")

        # Rule 5: Night transaction
        if tx.timestamp:
            try:
                tx_hour = datetime.fromisoformat(tx.timestamp.replace("Z", "+00:00")).hour
                if tx_hour >= 23 or tx_hour < 5:
                    triggered_rules.append(self._trigger_rule("FR005", f"Transaction at {tx_hour}:00 — unusual hours"))
                    total_risk += 15
                    factors.append("night_transaction")
            except (ValueError, TypeError):
                pass

        # Rule 6: New payee high value
        if req.recent_transactions is not None:
            known_counterparties = set()
            for t in req.recent_transactions:
                cp = t.get("counterparty")
                if cp:
                    known_counterparties.add(cp.lower())
            if tx.counterparty and tx.counterparty.lower() not in known_counterparties and tx.amount > 5000:
                triggered_rules.append(self._trigger_rule("FR006", f"New payee '{tx.counterparty}' receiving ${tx.amount:,.2f}"))
                total_risk += 25
                factors.append("new_payee_high_value")

        # Rule 7: Cross-border velocity
        if tx.is_international and req.recent_transactions:
            intl_count = sum(1 for t in req.recent_transactions if t.get("is_international"))
            if intl_count >= 3:
                triggered_rules.append(self._trigger_rule("FR007", f"{intl_count} international transactions in window"))
                total_risk += 30
                factors.append("cross_border_velocity")

        # Rule 8: Account takeover — new device + high value
        if req.known_devices and tx.device_id:
            if tx.device_id not in req.known_devices:
                if tx.amount > 3000:
                    triggered_rules.append(self._trigger_rule("FR008", f"New device '{tx.device_id[:12]}...' + ${tx.amount:,.2f}"))
                    total_risk += 40
                    factors.append("account_takeover_indicator")

        # Rule 9: Daily velocity vs average
        if req.avg_monthly_transactions and req.recent_transactions:
            daily_avg = req.avg_monthly_transactions / 30
            if daily_avg > 0 and len(req.recent_transactions) > daily_avg * 3:
                triggered_rules.append(self._trigger_rule("FR010", f"Daily volume {len(req.recent_transactions)}x above normal"))
                total_risk += 25
                factors.append("velocity_exceeded")

        # Rule 10: Amount deviation from average
        if req.avg_transaction_amount and req.avg_transaction_amount > 0:
            deviation_ratio = tx.amount / req.avg_transaction_amount
            if deviation_ratio > 5:
                triggered_rules.append(self._trigger_rule("FR001", f"Amount {deviation_ratio:.1f}x above average (${req.avg_transaction_amount:,.2f})"))
                total_risk += 20
                factors.append("amount_deviation")

        # Cap total risk at 100
        total_risk = min(total_risk, 100.0)

        # Determine risk level
        if total_risk >= 70:
            risk_level = "critical"
            recommendation = "BLOCK"
        elif total_risk >= 45:
            risk_level = "high"
            recommendation = "HOLD_FOR_REVIEW"
        elif total_risk >= 25:
            risk_level = "medium"
            recommendation = "FLAG"
        else:
            risk_level = "low"
            recommendation = "APPROVE"

        return {
            "transaction_id": tx.transaction_id or str(uuid.uuid4())[:8],
            "fraud_score": round(total_risk, 1),
            "risk_level": risk_level,
            "recommendation": recommendation,
            "rules_triggered": len(triggered_rules),
            "triggered_rules": triggered_rules,
            "risk_factors": factors,
            "explanation": self._build_explanation(triggered_rules, total_risk),
            "requires_2fa": total_risk >= 35,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _trigger_rule(self, rule_id: str, detail: str) -> Dict[str, Any]:
        rule = next((r for r in FRAUD_RULES if r["rule_id"] == rule_id), {})
        return {
            "rule_id": rule_id,
            "name": rule.get("name", "Unknown"),
            "severity": rule.get("severity", "unknown"),
            "risk_score": rule.get("risk_score", 0),
            "detail": detail,
        }

    def _build_explanation(self, rules: List[Dict], score: float) -> str:
        if not rules:
            return "Transaction passed all fraud checks. No suspicious patterns detected."
        top_rules = sorted(rules, key=lambda r: r.get("risk_score", 0), reverse=True)[:3]
        rule_names = [f"{r['name']} ({r['severity']})" for r in top_rules]
        return f"Fraud score {score:.0f}/100. Key triggers: {'; '.join(rule_names)}."


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 2: KYC / IDENTITY VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════

class KYCEngine:
    """Know Your Customer verification: sanctions, PEP, document validation."""

    def verify(self, req: KYCRequest) -> Dict[str, Any]:
        checks = []
        risk_score = 0
        flags = []

        # 1. Sanctions screening
        if req.sanctions_screen:
            sanctions_result = self._screen_sanctions(req.full_name)
            checks.append(sanctions_result)
            if sanctions_result["match_found"]:
                risk_score += 100
                flags.append("SANCTIONS_MATCH")

        # 2. PEP screening
        pep_result = self._screen_pep(req.full_name)
        checks.append(pep_result)
        if pep_result["match_found"]:
            risk_score += 40
            flags.append("PEP_MATCH")

        # 3. High-risk country check
        if req.country_of_residence:
            country_check = self._check_country_risk(req.country_of_residence)
            checks.append(country_check)
            if country_check["risk_level"] in ("high", "critical"):
                risk_score += 30
                flags.append("HIGH_RISK_COUNTRY")

        # 4. Document validation
        if req.document_type:
            doc_check = self._validate_document(req.document_type, req.document_number)
            checks.append(doc_check)
            if not doc_check["valid"]:
                risk_score += 15
                flags.append("DOCUMENT_INVALID")

        # 5. Source of funds check
        if req.source_of_funds:
            sof_check = self._check_source_of_funds(req.source_of_funds)
            checks.append(sof_check)
            if sof_check["risk_level"] == "high":
                risk_score += 20
                flags.append("HIGH_RISK_SOURCE_OF_FUNDS")

        # 6. Occupation risk
        if req.occupation:
            occ_check = self._check_occupation_risk(req.occupation)
            checks.append(occ_check)
            if occ_check["risk_level"] == "high":
                risk_score += 15
                flags.append("HIGH_RISK_OCCUPATION")

        # 7. Income consistency
        if req.annual_income and req.occupation:
            income_check = self._check_income_consistency(req.annual_income, req.occupation)
            checks.append(income_check)
            if not income_check["consistent"]:
                risk_score += 10
                flags.append("INCOME_INCONSISTENT")

        risk_score = min(risk_score, 100)

        if risk_score >= 80:
            risk_rating = "critical"
            decision = "REJECT"
        elif risk_score >= 50:
            risk_rating = "high"
            decision = "ESCALATE_TO_COMPLIANCE"
        elif risk_score >= 25:
            risk_rating = "medium"
            decision = "ENHANCED_DUE_DILIGENCE"
        else:
            risk_rating = "low"
            decision = "APPROVED"

        return {
            "customer_id": req.customer_id or str(uuid.uuid4())[:8],
            "full_name": req.full_name,
            "risk_score": risk_score,
            "risk_rating": risk_rating,
            "decision": decision,
            "flags": flags,
            "checks_performed": checks,
            "sanctions_cleared": not any(c.get("match_found") for c in checks if c.get("check_type") == "sanctions"),
            "pep_cleared": not any(c.get("match_found") for c in checks if c.get("check_type") == "pep"),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _screen_sanctions(self, name: str) -> Dict[str, Any]:
        name_lower = name.lower().strip()
        matches = []
        for entry in SANCTIONS_LIST:
            # Exact match
            if name_lower == entry["name"].lower():
                matches.append({"entity_id": entry["entity_id"], "match_type": "exact", "score": 100})
            # Partial / fuzzy — check if all significant words appear
            else:
                name_words = set(name_lower.split())
                entity_words = set(entry["name"].lower().split())
                common = name_words & entity_words
                if len(common) >= 2 and len(common) / max(len(entity_words), 1) >= 0.5:
                    match_score = int(100 * len(common) / max(len(entity_words), 1))
                    matches.append({"entity_id": entry["entity_id"], "match_type": "partial", "score": match_score})

        best_match = max(matches, key=lambda m: m["score"]) if matches else None
        return {
            "check_type": "sanctions",
            "match_found": len(matches) > 0 and best_match and best_match["score"] >= 80,
            "matches": matches[:5],
            "best_match": best_match,
            "cleared": len(matches) == 0,
        }

    def _screen_pep(self, name: str) -> Dict[str, Any]:
        name_lower = name.lower().strip()
        matches = []
        for entry in PEP_LIST:
            if name_lower == entry["name"].lower():
                matches.append({"entity_id": entry["entity_id"], "position": entry["position"], "risk_level": entry["risk_level"], "match_type": "exact"})
            else:
                name_words = set(name_lower.split())
                entity_words = set(entry["name"].lower().split())
                common = name_words & entity_words
                if len(common) >= 2 and len(common) / max(len(entity_words), 1) >= 0.5:
                    matches.append({"entity_id": entry["entity_id"], "position": entry["position"], "risk_level": entry["risk_level"], "match_type": "partial"})

        return {
            "check_type": "pep",
            "match_found": len(matches) > 0,
            "matches": matches[:5],
            "cleared": len(matches) == 0,
        }

    def _check_country_risk(self, country_code: str) -> Dict[str, Any]:
        code = country_code.upper()
        for entry in HIGH_RISK_COUNTRIES["blacklist"]:
            if code == entry["code"]:
                return {"check_type": "country_risk", "country": code, "risk_level": "critical", "reason": entry["reason"], "list": "blacklist"}
        for entry in HIGH_RISK_COUNTRIES["greylist"]:
            if code == entry["code"]:
                return {"check_type": "country_risk", "country": code, "risk_level": "high", "reason": entry["reason"], "list": "greylist"}
        return {"check_type": "country_risk", "country": code, "risk_level": "low", "reason": "Not on any high-risk list", "list": "none"}

    def _validate_document(self, doc_type: str, doc_number: Optional[str]) -> Dict[str, Any]:
        doc_info = next((d for d in KYC_DOCUMENT_TYPES if d["type"] == doc_type), None)
        if not doc_info:
            return {"check_type": "document", "valid": False, "reason": f"Unknown document type: {doc_type}"}
        if not doc_number:
            return {"check_type": "document", "valid": False, "reason": "No document number provided"}
        # Basic format validation
        is_valid_format = len(doc_number) >= 5 and doc_number.replace("-", "").replace(" ", "").isalnum()
        return {
            "check_type": "document",
            "valid": is_valid_format,
            "document_type": doc_info["name"],
            "fields_required": doc_info["fields"],
            "reason": "Format valid" if is_valid_format else "Invalid document number format",
        }

    def _check_source_of_funds(self, sof: str) -> Dict[str, Any]:
        high_risk_sof = ["gambling", "cryptocurrency", "cash_intensive", "unregulated", "remittance"]
        medium_risk_sof = ["freelance", "consulting", "tips", "informal_sector"]
        sof_lower = sof.lower()
        if any(hr in sof_lower for hr in high_risk_sof):
            return {"check_type": "source_of_funds", "risk_level": "high", "source": sof}
        if any(mr in sof_lower for mr in medium_risk_sof):
            return {"check_type": "source_of_funds", "risk_level": "medium", "source": sof}
        return {"check_type": "source_of_funds", "risk_level": "low", "source": sof}

    def _check_occupation_risk(self, occupation: str) -> Dict[str, Any]:
        high_risk = ["politician", "government official", "military", "casino", "cash business", "msb", "money service"]
        medium_risk = ["self-employed", "consultant", "importer", "exporter", "real estate", "jewelry", "car dealer"]
        occ_lower = occupation.lower()
        if any(hr in occ_lower for hr in high_risk):
            return {"check_type": "occupation_risk", "risk_level": "high", "occupation": occupation}
        if any(mr in occ_lower for mr in medium_risk):
            return {"check_type": "occupation_risk", "risk_level": "medium", "occupation": occupation}
        return {"check_type": "occupation_risk", "risk_level": "low", "occupation": occupation}

    def _check_income_consistency(self, income: float, occupation: str) -> Dict[str, Any]:
        # Simple plausibility check against typical income ranges
        low_income_occupations = {"student": (0, 25000), "retired": (0, 50000), "unemployed": (0, 5000)}
        medium_income = (25000, 200000)
        high_income_occupations = {"doctor": (150000, 1000000), "lawyer": (100000, 1000000), "executive": (200000, 5000000)}

        occ_lower = occupation.lower()
        for occ_key, (low, high) in low_income_occupations.items():
            if occ_key in occ_lower:
                return {"check_type": "income_consistency", "consistent": low <= income <= high, "expected_range": f"${low:,.0f}-${high:,.0f}", "actual": income}
        for occ_key, (low, high) in high_income_occupations.items():
            if occ_key in occ_lower:
                return {"check_type": "income_consistency", "consistent": low <= income <= high, "expected_range": f"${low:,.0f}-${high:,.0f}", "actual": income}
        return {"check_type": "income_consistency", "consistent": medium_income[0] <= income <= medium_income[1], "expected_range": f"${medium_income[0]:,.0f}-${medium_income[1]:,.0f}", "actual": income}


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 3: AML TRANSACTION MONITORING
# ═══════════════════════════════════════════════════════════════════════════════

class AMLTransactionMonitor:
    """Anti-Money Laundering transaction pattern detection and SAR generation."""

    def analyze(self, req: AMLTransactionRequest) -> Dict[str, Any]:
        alerts = []
        patterns_detected = []
        tx_list = req.transactions

        # 1. Structuring detection
        structuring = self._detect_structuring(tx_list)
        if structuring["detected"]:
            alerts.append(structuring["alert"])
            patterns_detected.append("structuring")

        # 2. Layering (rapid movement)
        layering = self._detect_layering(tx_list)
        if layering["detected"]:
            alerts.append(layering["alert"])
            patterns_detected.append("layering")

        # 3. Shell company / high-risk jurisdiction
        shell = self._detect_high_risk_jurisdictions(tx_list)
        if shell["detected"]:
            alerts.append(shell["alert"])
            patterns_detected.append("high_risk_jurisdiction")

        # 4. Cash intensive patterns
        cash = self._detect_cash_intensive(tx_list, req.account_type)
        if cash["detected"]:
            alerts.append(cash["alert"])
            patterns_detected.append("cash_intensive")

        # 5. Third-party funding
        third_party = self._detect_third_party_funding(tx_list)
        if third_party["detected"]:
            alerts.append(third_party["alert"])
            patterns_detected.append("third_party_funding")

        # 6. Dormant account activity
        dormant = self._detect_dormant_activity(req)
        if dormant["detected"]:
            alerts.append(dormant["alert"])
            patterns_detected.append("dormant_activity")

        # Calculate aggregate risk
        total_risk = sum(a.get("risk_score", 0) for a in alerts)
        total_risk = min(total_risk, 100)

        # Determine SAR filing requirement
        sar_required = total_risk >= 60
        ctr_required = any(
            t.amount >= REGULATORY_THRESHOLDS["ctr_threshold_usd"]
            for t in tx_list
        )

        result = {
            "account_id": req.account_id,
            "account_type": req.account_type,
            "transactions_analyzed": len(tx_list),
            "alerts_triggered": len(alerts),
            "alerts": alerts,
            "patterns_detected": patterns_detected,
            "aggregate_risk_score": total_risk,
            "risk_level": self._risk_level(total_risk),
            "sar_filing_required": sar_required,
            "sar_filing_deadline": (datetime.utcnow() + timedelta(days=REGULATORY_THRESHOLDS["sar_filing_days"])).isoformat() if sar_required else None,
            "ctr_filing_required": ctr_required,
            "ctr_filing_deadline": (datetime.utcnow() + timedelta(days=REGULATORY_THRESHOLDS["ctr_filing_days"])).isoformat() if ctr_required else None,
            "recommendation": self._recommendation(total_risk, patterns_detected),
            "timestamp": datetime.utcnow().isoformat(),
        }

        if sar_required:
            result["sar_draft"] = self._generate_sar_draft(req, alerts, patterns_detected)

        return result

    def _detect_structuring(self, transactions: List[Transaction]) -> Dict[str, Any]:
        threshold = REGULATORY_THRESHOLDS["ctr_threshold_usd"]
        deposits_below_threshold = [
            t for t in transactions
            if t.type in ("credit", "deposit") and t.amount < threshold and t.amount > threshold * 0.5
        ]
        if len(deposits_below_threshold) >= 3:
            total = sum(t.amount for t in deposits_below_threshold)
            return {
                "detected": True,
                "alert": {
                    "pattern_id": "SAR001",
                    "pattern_name": "Structuring / Smurfing",
                    "severity": "critical",
                    "risk_score": 85,
                    "detail": f"{len(deposits_below_threshold)} deposits just below ${threshold:,.0f} threshold (total: ${total:,.2f})",
                    "transactions": [t.transaction_id for t in deposits_below_threshold if t.transaction_id],
                },
            }
        return {"detected": False}

    def _detect_layering(self, transactions: List[Transaction]) -> Dict[str, Any]:
        credits = [t for t in transactions if t.type in ("credit", "deposit")]
        debits = [t for t in transactions if t.type in ("debit", "transfer", "wire")]
        if credits and debits:
            credit_total = sum(t.amount for t in credits)
            debit_total = sum(t.amount for t in debits)
            # Pass-through: credits ≈ debits within short window
            if credit_total > 0 and debit_total > 0:
                ratio = debit_total / credit_total
                if ratio > 0.8:
                    return {
                        "detected": True,
                        "alert": {
                            "pattern_id": "SAR002",
                            "pattern_name": "Rapid Movement of Funds",
                            "severity": "high",
                            "risk_score": 80,
                            "detail": f"Credit ${credit_total:,.2f} → Debit ${debit_total:,.2f} (ratio: {ratio:.2f})",
                            "detail": f"Pass-through pattern: ${credit_total:,.2f} in, ${debit_total:,.2f} out (ratio: {ratio:.2f})",
                        },
                    }
        return {"detected": False}

    def _detect_high_risk_jurisdictions(self, transactions: List[Transaction]) -> Dict[str, Any]:
        hr_jurisdictions = set()
        for t in transactions:
            if t.counterparty_country:
                for bl in HIGH_RISK_COUNTRIES["blacklist"]:
                    if t.counterparty_country.upper() == bl["code"]:
                        hr_jurisdictions.add((bl["code"], bl["name"], "blacklist"))
                for gl in HIGH_RISK_COUNTRIES["greylist"]:
                    if t.counterparty_country.upper() == gl["code"]:
                        hr_jurisdictions.add((gl["code"], gl["name"], "greylist"))

        if hr_jurisdictions:
            details = [f"{name} ({list_type})" for code, name, list_type in hr_jurisdictions]
            is_blacklisted = any(lt == "blacklist" for _, _, lt in hr_jurisdictions)
            return {
                "detected": True,
                "alert": {
                    "pattern_id": "SAR003",
                    "pattern_name": "High-Risk Jurisdiction Activity",
                    "severity": "critical" if is_blacklisted else "high",
                    "risk_score": 90 if is_blacklisted else 70,
                    "detail": f"Transactions involving: {', '.join(details)}",
                },
            }
        return {"detected": False}

    def _detect_cash_intensive(self, transactions: List[Transaction], account_type: str) -> Dict[str, Any]:
        cash_txns = [t for t in transactions if t.merchant_category in ("cash", "atm", "cashier_check")]
        if len(transactions) > 0:
            cash_ratio = len(cash_txns) / len(transactions)
            if cash_ratio > 0.6:
                return {
                    "detected": True,
                    "alert": {
                        "pattern_id": "SAR004",
                        "pattern_name": "Cash Intensive Activity",
                        "severity": "high" if account_type == "individual" else "medium",
                        "risk_score": 65 if account_type == "individual" else 45,
                        "detail": f"Cash transactions: {cash_ratio:.0%} of all activity ({len(cash_txns)}/{len(transactions)})",
                    },
                }
        return {"detected": False}

    def _detect_third_party_funding(self, transactions: List[Transaction]) -> Dict[str, Any]:
        unique_senders = set()
        for t in transactions:
            if t.type in ("credit", "deposit") and t.counterparty:
                unique_senders.add(t.counterparty.lower())
        if len(unique_senders) >= 5:
            return {
                "detected": True,
                "alert": {
                    "pattern_id": "SAR006",
                    "pattern_name": "Third-Party Funding",
                    "severity": "high",
                    "risk_score": 65,
                    "detail": f"{len(unique_senders)} unique funding sources detected",
                },
            }
        return {"detected": False}

    def _detect_dormant_activity(self, req: AMLTransactionRequest) -> Dict[str, Any]:
        if req.account_open_date:
            try:
                open_date = datetime.fromisoformat(req.account_open_date.replace("Z", "+00:00"))
                dormancy_days = (datetime.utcnow() - open_date).days
                if dormancy_days > 90 and len(req.transactions) > 10:
                    return {
                        "detected": True,
                        "alert": {
                            "pattern_id": "SAR007",
                            "pattern_name": "Dormant Account Activity",
                            "severity": "medium",
                            "risk_score": 55,
                            "detail": f"Account dormant for {dormancy_days} days, now has {len(req.transactions)} transactions",
                        },
                    }
            except (ValueError, TypeError):
                pass
        return {"detected": False}

    def _risk_level(self, score: float) -> str:
        if score >= 80: return "critical"
        if score >= 60: return "high"
        if score >= 35: return "medium"
        return "low"

    def _recommendation(self, risk: float, patterns: List[str]) -> str:
        if risk >= 80:
            return "IMMEDIATE_SUSPENSION — File SAR within 24 hours, freeze account pending investigation"
        if risk >= 60:
            return "FILE_SAR — Suspicious activity detected, file SAR within 30 days"
        if risk >= 35:
            return "ENHANCED_MONITORING — Increase surveillance, review account in 30 days"
        return "NO_ACTION — No suspicious patterns detected"

    def _generate_sar_draft(self, req: AMLTransactionRequest, alerts: List[Dict], patterns: List[str]) -> Dict[str, Any]:
        pattern_descriptions = {
            "structuring": "Customer made multiple cash deposits structured below the $10,000 CTR threshold, consistent with structuring to evade reporting requirements.",
            "layering": "Funds were received and rapidly transferred out in a pattern consistent with layering, a technique used to obscure the origin of illicit funds.",
            "high_risk_jurisdiction": "Transactions involved counterparty jurisdictions identified on FATF grey/black lists or OFAC sanctions programs.",
            "cash_intensive": "Account activity shows disproportionately high cash transactions inconsistent with the declared account purpose.",
            "third_party_funding": "Account received funds from multiple unrelated third parties, suggesting potential funnel account activity.",
            "dormant_activity": "Previously dormant account exhibited sudden, high-volume activity inconsistent with historical patterns.",
        }
        narrative_parts = []
        for p in patterns:
            if p in pattern_descriptions:
                narrative_parts.append(pattern_descriptions[p])

        total_amount = sum(t.amount for t in req.transactions)
        return {
            "sar_type": "initial",
            "account_id": req.account_id,
            "account_type": req.account_type,
            "activity_period": f"{len(req.transactions)} transactions analyzed",
            "total_amount_involved": total_amount,
            "suspicious_patterns": patterns,
            "alerts_summary": [{"pattern": a["pattern_name"], "severity": a["severity"], "risk_score": a["risk_score"]} for a in alerts],
            "narrative": " ".join(narrative_parts),
            "recommended_actions": [
                "File SAR with FinCEN within 30 days",
                "Preserve all transaction records",
                "Do not tip off the customer",
                "Assign investigator for case review",
            ],
            "filing_deadline": (datetime.utcnow() + timedelta(days=REGULATORY_THRESHOLDS["sar_filing_days"])).strftime("%Y-%m-%d"),
        }


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 4: CREDIT SCORING
# ═══════════════════════════════════════════════════════════════════════════════

class CreditScoringEngine:
    """Real credit risk assessment using FICO-like factor weighting."""

    def score(self, req: CreditScoreRequest) -> Dict[str, Any]:
        factor_scores = {}
        explanations = []

        # 1. Payment History (35%)
        payment_score = self._score_payment_history(req)
        factor_scores["payment_history"] = payment_score
        explanations.append(f"Payment history: {payment_score['label']} ({payment_score['score']}/100)")

        # 2. Credit Utilization (30%)
        utilization_score = self._score_utilization(req)
        factor_scores["credit_utilization"] = utilization_score
        explanations.append(f"Credit utilization: {utilization_score['label']} ({utilization_score['score']}/100)")

        # 3. Credit History Length (15%)
        history_score = self._score_history_length(req)
        factor_scores["credit_history_length"] = history_score
        explanations.append(f"Credit history: {history_score['label']} ({history_score['score']}/100)")

        # 4. Credit Mix (10%)
        mix_score = self._score_credit_mix(req)
        factor_scores["credit_mix"] = mix_score
        explanations.append(f"Credit mix: {mix_score['label']} ({mix_score['score']}/100)")

        # 5. New Credit Inquiries (10%)
        inquiry_score = self._score_inquiries(req)
        factor_scores["new_credit_inquiries"] = inquiry_score
        explanations.append(f"Recent inquiries: {inquiry_score['label']} ({inquiry_score['score']}/100)")

        # Weighted calculation
        weighted_score = 0
        for factor_name, factor_data in CREDIT_SCORE_FACTORS.items():
            weight = factor_data["weight"]
            fs = factor_scores.get(factor_name, {})
            raw_score = fs.get("score", 50)
            weighted_score += raw_score * weight

        # Map to 300-850 range (FICO-like)
        credit_score = int(300 + (weighted_score / 100) * 550)
        credit_score = max(300, min(850, credit_score))

        # Get rating
        rating_info = self._get_rating(credit_score)

        # DTI calculation
        dti = None
        dti_rating = None
        if req.annual_income and req.annual_income > 0 and req.monthly_debt_payments is not None:
            monthly_income = req.annual_income / 12
            dti = req.monthly_debt_payments / monthly_income if monthly_income > 0 else None
            if dti is not None:
                dti_rating = next(
                    (t for t in DTI_THRESHOLDS if dti <= t["max_ratio"]),
                    DTI_THRESHOLDS[-1],
                )

        # Approval likelihood for common products
        approval_estimates = self._estimate_approvals(credit_score, dti)

        return {
            "customer_id": req.customer_id or str(uuid.uuid4())[:8],
            "credit_score": credit_score,
            "score_range": "300-850 (FICO-like)",
            "rating": rating_info["rating"],
            "risk_class": rating_info["risk_class"],
            "factor_scores": factor_scores,
            "weighted_average": round(weighted_score, 1),
            "dti_ratio": round(dti, 4) if dti is not None else None,
            "dti_rating": dti_rating["rating"] if dti_rating else None,
            "dti_risk": dti_rating["risk"] if dti_rating else None,
            "approval_estimates": approval_estimates,
            "improvement_suggestions": self._suggest_improvements(factor_scores),
            "explanations": explanations,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _score_payment_history(self, req: CreditScoreRequest) -> Dict[str, Any]:
        if req.has_bankruptcy:
            return {"score": 0, "label": "Bankruptcy on record", "range": "0"}
        if req.has_foreclosure:
            return {"score": 10, "label": "Foreclosure on record", "range": "0-20"}
        total_late = req.num_late_payments_30 + req.num_late_payments_60 + req.num_late_payments_90
        if total_late == 0:
            return {"score": 90, "label": "No late payments", "range": "80-90"}
        if req.num_late_payments_90 > 0:
            return {"score": 15, "label": f"90+ day lates: {req.num_late_payments_90}", "range": "0-20"}
        if req.num_late_payments_60 > 0:
            return {"score": 40, "label": f"60+ day lates: {req.num_late_payments_60}", "range": "30-50"}
        if total_late <= 2:
            return {"score": 65, "label": f"{total_late} late payments (30-day)", "range": "50-70"}
        return {"score": 35, "label": f"{total_late} late payments", "range": "20-50"}

    def _score_utilization(self, req: CreditScoreRequest) -> Dict[str, Any]:
        if req.total_credit_limit <= 0:
            return {"score": 10, "label": "No credit limit", "range": "0-20"}
        utilization = req.total_credit_used / req.total_credit_limit
        if utilization <= 0.10:
            return {"score": 95, "label": f"{utilization:.0%} utilization", "range": "0-10%"}
        if utilization <= 0.30:
            return {"score": 80, "label": f"{utilization:.0%} utilization", "range": "11-30%"}
        if utilization <= 0.50:
            return {"score": 55, "label": f"{utilization:.0%} utilization", "range": "31-50%"}
        if utilization <= 0.75:
            return {"score": 30, "label": f"{utilization:.0%} utilization", "range": "51-75%"}
        if utilization <= 1.0:
            return {"score": 10, "label": f"{utilization:.0%} utilization", "range": "76-100%"}
        return {"score": 0, "label": f"{utilization:.0%} — over limit", "range": ">100%"}

    def _score_history_length(self, req: CreditScoreRequest) -> Dict[str, Any]:
        years = req.credit_history_years
        if years >= 20:
            return {"score": 95, "label": f"{years:.0f} years", "range": "20+ years"}
        if years >= 10:
            return {"score": 80, "label": f"{years:.0f} years", "range": "10-19 years"}
        if years >= 5:
            return {"score": 65, "label": f"{years:.0f} years", "range": "5-9 years"}
        if years >= 2:
            return {"score": 45, "label": f"{years:.0f} years", "range": "2-4 years"}
        return {"score": 25, "label": f"{years:.1f} years", "range": "<2 years"}

    def _score_credit_mix(self, req: CreditScoreRequest) -> Dict[str, Any]:
        types = set(req.account_types)
        if len(types) >= 3:
            return {"score": 90, "label": f"{len(types)} types: {', '.join(types)}", "range": "3+ types"}
        if len(types) == 2:
            return {"score": 70, "label": f"{len(types)} types: {', '.join(types)}", "range": "2 types"}
        if len(types) == 1:
            return {"score": 45, "label": f"1 type: {', '.join(types)}", "range": "1 type"}
        return {"score": 10, "label": "No active credit", "range": "None"}

    def _score_inquiries(self, req: CreditScoreRequest) -> Dict[str, Any]:
        n = req.num_hard_inquiries_12m
        if n == 0:
            return {"score": 95, "label": "No inquiries", "range": "0"}
        if n <= 2:
            return {"score": 75, "label": f"{n} inquiries", "range": "1-2"}
        if n <= 5:
            return {"score": 45, "label": f"{n} inquiries", "range": "3-5"}
        return {"score": 15, "label": f"{n} inquiries", "range": "6+"}

    def _get_rating(self, score: int) -> Dict[str, str]:
        for r in CREDIT_SCORE_RANGES:
            if r["min"] <= score <= r["max"]:
                return {"rating": r["rating"], "risk_class": r["risk_class"]}
        return {"rating": "Unknown", "risk_class": "X"}

    def _estimate_approvals(self, credit_score: int, dti: Optional[float]) -> Dict[str, Any]:
        estimates = {}
        # Mortgage
        if credit_score >= 740 and (dti is None or dti <= 0.36):
            estimates["mortgage"] = {"likelihood": "high", "notes": "Qualifies for prime rates"}
        elif credit_score >= 620 and (dti is None or dti <= 0.43):
            estimates["mortgage"] = {"likelihood": "moderate", "notes": "May qualify with conditions"}
        else:
            estimates["mortgage"] = {"likelihood": "low", "notes": "May need co-signer or larger down payment"}

        # Auto loan
        if credit_score >= 680:
            estimates["auto_loan"] = {"likelihood": "high", "notes": "Good auto loan rates available"}
        elif credit_score >= 580:
            estimates["auto_loan"] = {"likelihood": "moderate", "notes": "May qualify with higher rate"}
        else:
            estimates["auto_loan"] = {"likelihood": "low", "notes": "Subprime rates or co-signer likely"}

        # Credit card
        if credit_score >= 700:
            estimates["credit_card"] = {"likelihood": "high", "notes": "Qualifies for premium cards"}
        elif credit_score >= 600:
            estimates["credit_card"] = {"likelihood": "moderate", "notes": "Qualifies for standard cards"}
        else:
            estimates["credit_card"] = {"likelihood": "low", "notes": "Secured card or subprime likely"}

        return estimates

    def _suggest_improvements(self, factor_scores: Dict) -> List[str]:
        suggestions = []
        ph = factor_scores.get("payment_history", {}).get("score", 50)
        cu = factor_scores.get("credit_utilization", {}).get("score", 50)
        hl = factor_scores.get("credit_history_length", {}).get("score", 50)
        cm = factor_scores.get("credit_mix", {}).get("score", 50)
        nc = factor_scores.get("new_credit_inquiries", {}).get("score", 50)

        if cu < 80:
            suggestions.append("Reduce credit utilization below 30% by paying down balances")
        if ph < 80:
            suggestions.append("Set up autopay to ensure no future late payments")
        if nc < 75:
            suggestions.append("Avoid new credit applications for 6-12 months")
        if cm < 70:
            suggestions.append("Consider diversifying credit types (revolving + installment)")
        if hl < 65:
            suggestions.append("Keep oldest accounts open to build credit history length")
        if not suggestions:
            suggestions.append("Maintain current positive credit habits")
        return suggestions


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 5: TRANSACTION ANOMALY DETECTION
# ═══════════════════════════════════════════════════════════════════════════════

class TransactionAnomalyDetector:
    """Statistical anomaly detection for transaction patterns."""

    def analyze(self, transactions: List[Transaction], account_id: str) -> Dict[str, Any]:
        if not transactions:
            return {"account_id": account_id, "anomalies": [], "summary": "No transactions to analyze"}

        amounts = [t.amount for t in transactions]
        anomalies = []

        # Statistical analysis
        avg_amount = mean(amounts)
        std_amount = stdev(amounts) if len(amounts) > 1 else 0

        # Z-score based anomaly detection
        for tx in transactions:
            if std_amount > 0:
                z_score = (tx.amount - avg_amount) / std_amount
            else:
                z_score = 0 if tx.amount == avg_amount else float('inf')

            if abs(z_score) > 2.5:
                anomalies.append({
                    "transaction_id": tx.transaction_id,
                    "amount": tx.amount,
                    "z_score": round(z_score, 2),
                    "type": "amount_anomaly",
                    "detail": f"Amount ${tx.amount:,.2f} is {abs(z_score):.1f} std devs from mean (${avg_amount:,.2f})",
                    "severity": "high" if abs(z_score) > 4 else "medium",
                })

        # Time-based anomalies
        if len(transactions) >= 3:
            timestamps = []
            for t in transactions:
                if t.timestamp:
                    try:
                        timestamps.append(datetime.fromisoformat(t.timestamp.replace("Z", "+00:00")))
                    except (ValueError, TypeError):
                        pass

            if len(timestamps) >= 3:
                # Check for unusual transaction frequency
                sorted_ts = sorted(timestamps)
                intervals = [(sorted_ts[i+1] - sorted_ts[i]).total_seconds() for i in range(len(sorted_ts)-1)]
                if intervals:
                    avg_interval = mean(intervals)
                    std_interval = stdev(intervals) if len(intervals) > 1 else 0
                    for i, interval in enumerate(intervals):
                        if std_interval > 0 and (interval - avg_interval) / std_interval < -2:
                            anomalies.append({
                                "transaction_id": transactions[i].transaction_id,
                                "type": "timing_anomaly",
                                "detail": f"Transactions {interval:.0f}s apart (avg: {avg_interval:.0f}s)",
                                "severity": "medium",
                            })

        # Geographic anomalies
        known_countries = set()
        for t in transactions:
            if t.counterparty_country:
                known_countries.add(t.counterparty_country)
        for t in transactions:
            if t.counterparty_country and t.counterparty_country not in known_countries:
                anomalies.append({
                    "transaction_id": t.transaction_id,
                    "type": "geographic_anomaly",
                    "detail": f"Transaction to {t.counterparty_country}",
                    "severity": "medium",
                })

        # Category shift detection
        categories = Counter()
        for t in transactions:
            if t.merchant_category:
                categories[t.merchant_category] += 1
        if categories:
            dominant = categories.most_common(1)[0]
            if dominant[1] / len(transactions) > 0.9:
                # Now check if any transaction deviates
                for t in transactions:
                    if t.merchant_category and t.merchant_category != dominant[0]:
                        anomalies.append({
                            "transaction_id": t.transaction_id,
                            "type": "category_anomaly",
                            "detail": f"Category '{t.merchant_category}' deviates from dominant '{dominant[0]}'",
                            "severity": "low",
                        })

        return {
            "account_id": account_id,
            "transactions_analyzed": len(transactions),
            "amount_stats": {
                "mean": round(avg_amount, 2),
                "std_dev": round(std_amount, 2),
                "min": round(min(amounts), 2),
                "max": round(max(amounts), 2),
                "median": round(sorted(amounts)[len(amounts)//2], 2),
            },
            "anomalies_found": len(anomalies),
            "anomalies": anomalies,
            "overall_anomaly_rate": round(len(anomalies) / len(transactions) * 100, 1),
            "timestamp": datetime.utcnow().isoformat(),
        }


# ═══════════════════════════════════════════════════════════════════════════════
# ENGINE 6: REGULATORY COMPLIANCE
# ═══════════════════════════════════════════════════════════════════════════════

class ComplianceEngine:
    """Regulatory compliance checking: CTR/SAR thresholds, record retention, etc."""

    def check(self, req: ComplianceCheckRequest) -> Dict[str, Any]:
        checks = []
        violations = []
        warnings = []

        # 1. CTR threshold check
        if req.transactions:
            large_txns = [t for t in req.transactions if t.amount >= REGULATORY_THRESHOLDS["ctr_threshold_usd"]]
            if large_txns:
                checks.append({
                    "check": "CTR_Threshold",
                    "status": "required",
                    "detail": f"{len(large_txns)} transactions >= ${REGULATORY_THRESHOLDS['ctr_threshold_usd']:,} require CTR filing",
                    "transactions": [t.transaction_id for t in large_txns if t.transaction_id],
                })

        # 2. Large transaction reporting
        if req.transactions:
            very_large = [t for t in req.transactions if t.amount >= REGULATORY_THRESHOLDS["large_transaction_threshold_usd"]]
            if very_large:
                checks.append({
                    "check": "Large_Transaction_Report",
                    "status": "required",
                    "detail": f"{len(very_large)} transactions >= ${REGULATORY_THRESHOLDS['large_transaction_threshold_usd']:,}",
                })

        # 3. International wire threshold
        if req.transactions:
            intl_wires = [t for t in req.transactions if t.is_international and t.amount >= REGULATORY_THRESHOLDS["international_wire_threshold_usd"]]
            if intl_wires:
                checks.append({
                    "check": "International_Wire_Report",
                    "status": "required",
                    "detail": f"{len(intl_wires)} international wires >= ${REGULATORY_THRESHOLDS['international_wire_threshold_usd']:,}",
                })

        # 4. Risk rating vs activity
        if req.customer_risk_rating == "high" and req.transactions:
            total_volume = sum(t.amount for t in req.transactions)
            if total_volume > 50000:
                violations.append({
                    "violation": "High_Risk_Customer_Volume",
                    "severity": "high",
                    "detail": f"High-risk customer with ${total_volume:,.2f} in volume",
                })

        # 5. Jurisdiction check
        if req.jurisdiction:
            code = req.jurisdiction.upper()
            for bl in HIGH_RISK_COUNTRIES["blacklist"]:
                if code == bl["code"]:
                    violations.append({
                        "violation": "Sanctions_Jurisdiction",
                        "severity": "critical",
                        "detail": f"Account in sanctioned jurisdiction: {bl['name']}",
                    })
            for gl in HIGH_RISK_COUNTRIES["greylist"]:
                if code == gl["code"]:
                    warnings.append({
                        "warning": "FATF_Grey_List_Jurisdiction",
                        "detail": f"Account in FATF grey-list jurisdiction: {gl['name']}",
                    })

        # 6. Balance vs activity check
        if req.account_balance is not None and req.transactions:
            total_credits = sum(t.amount for t in req.transactions if t.type in ("credit", "deposit"))
            if req.account_balance < 1000 and total_credits > 50000:
                warnings.append({
                    "warning": "Low_Balance_High_Volume",
                    "detail": f"Balance ${req.account_balance:,.2f} but ${total_credits:,.2f} in credits",
                })

        overall_status = "compliant"
        if violations:
            overall_status = "non_compliant" if any(v["severity"] == "critical" for v in violations) else "review_required"
        elif warnings:
            overall_status = "review_recommended"

        return {
            "account_id": req.account_id,
            "overall_status": overall_status,
            "checks_performed": len(checks) + len(violations) + len(warnings),
            "filing_requirements": checks,
            "violations": violations,
            "warnings": warnings,
            "regulatory_thresholds": REGULATORY_THRESHOLDS,
            "recommendation": self._recommendation(overall_status, violations, warnings),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _recommendation(self, status: str, violations: List, warnings: List) -> str:
        if status == "non_compliant":
            return "IMMEDIATE_ACTION — Critical compliance violations detected. Escalate to MLRO and legal."
        if status == "review_required":
            return "COMPLIANCE_REVIEW — Violations detected. Assign compliance officer for review within 5 business days."
        if status == "review_recommended":
            return "MONITOR — Warnings present. Monitor account and schedule periodic review."
        return "NO_ACTION — Account is compliant with current regulatory requirements."


# ═══════════════════════════════════════════════════════════════════════════════
# API ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/fraud/detect")
async def detect_fraud(req: FraudCheckRequest):
    """Real-time transaction fraud scoring with rule-based + pattern analysis."""
    engine = FraudDetectionEngine()
    result = engine.score(req)
    return {"status": "success", "result": result}


@router.post("/kyc/verify")
async def verify_kyc(req: KYCRequest):
    """KYC identity verification: sanctions screening, PEP check, document validation."""
    engine = KYCEngine()
    result = engine.verify(req)
    return {"status": "success", "result": result}


@router.post("/aml/monitor")
async def monitor_aml(req: AMLTransactionRequest):
    """AML transaction monitoring with SAR generation and pattern detection."""
    monitor = AMLTransactionMonitor()
    result = monitor.analyze(req)
    return {"status": "success", "result": result}


@router.post("/credit/score")
async def credit_score(req: CreditScoreRequest):
    """Credit risk scoring using FICO-like factor weighting."""
    engine = CreditScoringEngine()
    result = engine.score(req)
    return {"status": "success", "result": result}


class AnomalyRequest(BaseModel):
    account_id: str
    transactions: List[Transaction]


@router.post("/transactions/anomalies")
async def detect_anomalies(req: AnomalyRequest):
    """Statistical anomaly detection for transaction patterns."""
    detector = TransactionAnomalyDetector()
    result = detector.analyze(req.transactions, req.account_id)
    return {"status": "success", "result": result}


@router.post("/compliance/check")
async def check_compliance(req: ComplianceCheckRequest):
    """Regulatory compliance checking: CTR/SAR thresholds, sanctions, risk."""
    engine = ComplianceEngine()
    result = engine.check(req)
    return {"status": "success", "result": result}


@router.get("/health")
async def banking_health():
    """Banking module health check."""
    return {
        "status": "healthy",
        "module": "banking",
        "engines": [
            "FraudDetectionEngine",
            "KYCEngine",
            "AMLTransactionMonitor",
            "CreditScoringEngine",
            "TransactionAnomalyDetector",
            "ComplianceEngine",
        ],
        "sanctions_list_size": len(SANCTIONS_LIST),
        "pep_list_size": len(PEP_LIST),
        "fraud_rules_count": len(FRAUD_RULES),
        "aml_patterns_count": len(AML_SUSPICIOUS_PATTERNS),
    }
